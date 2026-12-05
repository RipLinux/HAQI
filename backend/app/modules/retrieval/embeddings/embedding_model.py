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
    """Lazy adapter for an explicitly selected embedding model (SentenceTransformers or ONNX FastEmbed)."""

    def __init__(self, model_id: str, device: str = "cpu") -> None:
        self.model_id = model_id
        self.device = device
        self._model: Any | None = None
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

                fastembed = importlib.import_module("fastembed")
                cache_dir = os.getenv("FASTEMBED_CACHE_PATH") or None
                self._model = fastembed.TextEmbedding(
                    model_name=self.model_id,
                    cache_dir=cache_dir,
                    local_files_only=bool(cache_dir),
                )
                self._backend = "fastembed"
                return self._model
            except ImportError as exc:
                raise RuntimeError(
                    "Install sentence-transformers or fastembed to use this provider"
                ) from exc
        return self._model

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
        if self._backend == "fastembed":
            vectors = list(model.embed(inputs))
            return [[float(value) for value in vector] for vector in vectors]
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
        if self._backend == "fastembed":
            vectors = list(model.embed([query_input]))
            return [float(value) for value in vectors[0]]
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
        if self._backend == "fastembed":
            probe = list(model.embed(["query: dimension probe"]))[0]
            self._dimension = len(probe)
            return self._dimension
        self._dimension = int(model.get_sentence_embedding_dimension())
        return self._dimension
