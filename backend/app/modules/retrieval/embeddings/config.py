"""Embedding configuration without importing or loading a model."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingConfig:
    model_id: str | None = None
    dimension: int | None = None
    device: str = "cpu"
    batch_size: int = 32

    @classmethod
    def from_environment(cls) -> "EmbeddingConfig":
        configured_dimension = os.getenv("EMBEDDING_DIMENSION")
        return cls(
            model_id=os.getenv("EMBEDDING_MODEL_ID"),
            dimension=(
                int(configured_dimension) if configured_dimension is not None else None
            ),
            device=os.getenv("EMBEDDING_DEVICE", cls.device),
            batch_size=int(os.getenv("EMBEDDING_BATCH_SIZE", str(cls.batch_size))),
        )
