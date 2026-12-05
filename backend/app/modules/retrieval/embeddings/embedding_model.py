"""Lazy embedding providers.

The real Sentence Transformers provider is intentionally optional. Importing this
module never downloads or initializes a model.
"""

import hashlib
import importlib
import math
from collections.abc import Sequence
from typing import Any


def _validate_texts(texts: Sequence[str]) -> None:
    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("Embedding inputs must contain non-empty strings")


class FakeEmbeddingProvider:
    """Deterministic, offline provider for unit tests and local plumbing."""

    def __init__(self, dimension: int, model_id: str = "fake-hash-v1") -> None:
        if dimension < 1:
            raise ValueError("Embedding dimension must be positive")
        self.dimension = dimension
        self.model_id = model_id

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        _validate_texts(texts)
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        _validate_texts([text])
        return self._embed(text)

    def get_embedding_dimension(self) -> int:
        return self.dimension

    def _embed(self, text: str) -> list[float]:
        vector: list[float] = []
        for index in range(self.dimension):
            digest = hashlib.sha256(f"{index}:{text}".encode()).digest()
            vector.append((int.from_bytes(digest[:8], "big") / 2**64) * 2 - 1)
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector]


class SentenceTransformerProvider:
    """Lazy adapter for an explicitly selected embedding model (SentenceTransformers or ONNX Runtime)."""

    def __init__(self, model_id: str, device: str = "cpu") -> None:
        self.model_id = model_id
        self.device = device
        self._model: Any | None = None
        self._tokenizer: Any | None = None
        self._backend: str | None = None
        self._dimension: int | None = None

    def _get_model(self) -> Any:
        if self._model is None:
            try:
                sentence_transformers = importlib.import_module("sentence_transformers")
                self._model = sentence_transformers.SentenceTransformer(
                    self.model_id,
                    device=self.device,
                    model_kwargs={"local_files_only": True},
                )
                self._backend = "sentence_transformers"
                return self._model
            except ImportError:
                pass

            try:
                import os

                ort = importlib.import_module("onnxruntime")
                tokenizers = importlib.import_module("tokenizers")
                model_dir = os.getenv("ONNX_E5_MODEL_DIR", "/app/models/e5-onnx")
                onnx_path = os.path.join(model_dir, "model.onnx")
                tok_path = os.path.join(model_dir, "tokenizer.json")
                if not os.path.isfile(onnx_path) or not os.path.isfile(tok_path):
                    raise RuntimeError(f"ONNX E5 model files not found in {model_dir}")
                self._tokenizer = tokenizers.Tokenizer.from_file(tok_path)
                self._tokenizer.enable_truncation(max_length=512)
                self._tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
                self._model = ort.InferenceSession(
                    onnx_path, providers=["CPUExecutionProvider"]
                )
                self._backend = "onnxruntime"
                return self._model
            except ImportError as exc:
                raise RuntimeError(
                    "Install sentence-transformers or onnxruntime+tokenizers to use this provider"
                ) from exc
        return self._model

    def _onnx_encode(self, texts: Sequence[str]) -> list[list[float]]:
        import numpy as np

        session = self._get_model()
        encodings = self._tokenizer.encode_batch(list(texts))
        input_ids = np.array([e.ids for e in encodings], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        input_names = {inp.name for inp in session.get_inputs()}
        feeds: dict[str, Any] = {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
        }
        if "token_type_ids" in input_names:
            feeds["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)
        last_hidden = session.run(None, feeds)[0]
        mask = attention_mask[:, :, None].astype(np.float32)
        summed = (last_hidden * mask).sum(axis=1)
        counts = np.clip(mask.sum(axis=1), a_min=1e-9, a_max=None)
        pooled = summed / counts
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        normalized = pooled / np.clip(norms, a_min=1e-12, a_max=None)
        return [[float(v) for v in row] for row in normalized]

    def _is_e5_model(self) -> bool:
        return "e5" in self.model_id.lower()

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        _validate_texts(texts)
        inputs = (
            [f"passage: {text}" for text in texts]
            if self._is_e5_model()
            else list(texts)
        )
        model = self._get_model()
        if self._backend == "onnxruntime":
            return self._onnx_encode(inputs)
        vectors = model.encode(
            inputs,
            convert_to_numpy=False,
            normalize_embeddings=True,
        )
        return [[float(value) for value in vector] for vector in vectors]

    def embed_query(self, text: str) -> list[float]:
        _validate_texts([text])
        query_input = f"query: {text}" if self._is_e5_model() else text
        model = self._get_model()
        if self._backend == "onnxruntime":
            return self._onnx_encode([query_input])[0]
        vectors = model.encode(
            [query_input],
            convert_to_numpy=False,
            normalize_embeddings=True,
        )
        return [float(value) for value in vectors[0]]

    def get_embedding_dimension(self) -> int:
        if self._dimension is not None:
            return self._dimension
        model = self._get_model()
        if self._backend == "onnxruntime":
            self._dimension = len(self._onnx_encode(["query: dimension probe"])[0])
            return self._dimension
        self._dimension = int(model.get_sentence_embedding_dimension())
        return self._dimension
