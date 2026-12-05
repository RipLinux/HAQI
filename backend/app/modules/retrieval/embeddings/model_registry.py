"""Small explicit registry; no model is downloaded automatically."""

from collections.abc import Callable

from .base import EmbeddingProvider
from .embedding_model import FakeEmbeddingProvider, SentenceTransformerProvider

ProviderFactory = Callable[[], EmbeddingProvider]


def get_embedding_provider(
    model_id: str, dimension: int | None = None
) -> EmbeddingProvider:
    if model_id == "fake-hash-v1":
        if dimension is None:
            raise ValueError("The fake provider requires an explicit test dimension")
        return FakeEmbeddingProvider(dimension=dimension, model_id=model_id)
    if dimension is not None:
        raise ValueError("Production embedding dimensions are derived from the selected model")
    return SentenceTransformerProvider(model_id=model_id)
