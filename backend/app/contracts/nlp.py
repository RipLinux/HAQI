"""NLP output contracts."""

from typing import Self

from pydantic import Field, model_validator

from app.contracts.common import ContractModel


class Entity(ContractModel):
    text: str
    label: str


class NlpOutput(ContractModel):
    intent: str | None = None
    entities: list[Entity] = Field(default_factory=list)
    normalized_query: str
    rewritten_query: str | None = None
    retrieval_query: str | None = None
    clarification_needed: bool = False
    clarification_question: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def validate_clarification_boundary(self) -> Self:
        """Ensure retrieval_query is blocked whenever clarification is required."""
        if self.clarification_needed:
            if self.retrieval_query is not None:
                raise ValueError("retrieval_query must be None when clarification_needed is True")
            if not self.clarification_question:
                raise ValueError(
                    "clarification_question is required when clarification_needed is True"
                )
        return self
