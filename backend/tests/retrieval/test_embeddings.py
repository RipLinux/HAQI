from math import isclose, sqrt
from types import SimpleNamespace

import pytest

from app.modules.retrieval.embeddings.config import EmbeddingConfig
from app.modules.retrieval.embeddings import embedding_model
from app.modules.retrieval.embeddings.embedding_model import (
    FakeEmbeddingProvider,
    SentenceTransformerProvider,
)


def test_fake_provider_is_deterministic_and_normalized() -> None:
    provider = FakeEmbeddingProvider(dimension=8)
    first = provider.embed_query("كيف أستخرج بطاقة؟")
    second = provider.embed_query("كيف أستخرج بطاقة؟")
    assert first == second
    assert isclose(sqrt(sum(value * value for value in first)), 1.0)


def test_fake_provider_rejects_empty_text() -> None:
    with pytest.raises(ValueError):
        FakeEmbeddingProvider(dimension=8).embed_query(" ")


def test_embedding_config_does_not_assume_a_model_or_dimension(monkeypatch) -> None:
    monkeypatch.delenv("EMBEDDING_MODEL_ID", raising=False)
    monkeypatch.delenv("EMBEDDING_DIMENSION", raising=False)

    config = EmbeddingConfig.from_environment()

    assert config.model_id is None
    assert config.dimension is None


def test_sentence_transformer_provider_never_downloads_models_implicitly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    constructor_args: dict[str, object] = {}
    model = object()

    def create_model(model_id: str, **kwargs: object) -> object:
        constructor_args["model_id"] = model_id
        constructor_args.update(kwargs)
        return model

    monkeypatch.setattr(
        embedding_model.importlib,
        "import_module",
        lambda name: SimpleNamespace(SentenceTransformer=create_model),
    )
    provider = SentenceTransformerProvider("organization/model")

    assert provider._get_model() is model
    assert constructor_args == {
        "model_id": "organization/model",
        "device": "cpu",
        "model_kwargs": {"local_files_only": True},
    }
