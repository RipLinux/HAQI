
"""Generate answers using a provider-independent LLM interface."""

from app.contracts.query import UserQuery
from app.modules.rag.context_builder import ContextBuildResult
from app.modules.rag.llm.base import LLMProvider
from app.modules.rag.llm.config import GenerationIdentity, LLMProviderError
from app.modules.rag.prompt_builder import PromptBuilder


class AnswerGenerator:
    """Coordinate prompt building and LLM response generation."""

    def __init__(
        self,
        provider: LLMProvider,
        prompt_builder: PromptBuilder | None = None,
    ) -> None:
        self.provider = provider
        self.prompt_builder = prompt_builder or PromptBuilder()

    def generate(
        self,
        query: UserQuery,
        context: ContextBuildResult,
    ) -> str:
        """Generate an answer from the user query and retrieved context."""

        response, _ = self.generate_with_metadata(query, context)
        return response

    def generate_with_metadata(
        self,
        query: UserQuery,
        context: ContextBuildResult,
    ) -> tuple[str, GenerationIdentity]:
        """Generate an answer and capture the provider/model identity."""
        prompt = self.prompt_builder.build(query, context)

        response = self.provider.generate(
            system_prompt=prompt.system_prompt,
            user_prompt=prompt.user_prompt,
        )

        if not isinstance(response, str) or not response.strip():
            raise LLMProviderError("LLM provider returned an empty or invalid response")

        identity = GenerationIdentity(
            provider_id=str(
                getattr(self.provider, "provider_id", type(self.provider).__name__)
            ),
            model_id=str(getattr(self.provider, "model_id", "unreported")),
            model_version=getattr(self.provider, "model_version", None),
        )
        return response.strip(), identity
