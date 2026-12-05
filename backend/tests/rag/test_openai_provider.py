from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.modules.rag.llm.config import (
    LLMConfigurationError,
    LLMProviderError,
    LLMTimeoutError,
)
from app.modules.rag.llm.openai_provider import OpenAIProvider, create_llm_provider


class FakeCompletions:
    def __init__(self, content="Grounded answer."):
        self.content = content
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=self.content)
                )
            ],
            model="test-model-v1",
        )


class FakeClient:
    def __init__(self, content="Grounded answer."):
        self.completions = FakeCompletions(content)
        self.chat = SimpleNamespace(completions=self.completions)


def test_openai_provider_uses_expected_model_and_prompts():
    client = FakeClient()
    provider = OpenAIProvider(
        api_key="test-key",
        model="test-model",
        client=client,
    )

    result = provider.generate("System rules", "User question")

    assert result == "Grounded answer."
    assert provider.provider_id == "openai"
    assert provider.model_id == "test-model"
    assert provider.model_version == "test-model-v1"
    assert client.completions.kwargs["model"] == "test-model"
    assert client.completions.kwargs["messages"] == [
        {"role": "system", "content": "System rules"},
        {"role": "user", "content": "User question"},
    ]


def test_openai_provider_strips_response():
    provider = OpenAIProvider(model="test-model", client=FakeClient("  Answer  "))
    assert provider.generate("System", "Question") == "Answer"


def test_openai_provider_rejects_missing_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(LLMConfigurationError, match="OPENAI_API_KEY"):
        OpenAIProvider(model="test-model")


@pytest.mark.parametrize(
    ("system_prompt", "user_prompt"),
    [("", "Question"), ("System", ""), (" ", "Question")],
)
def test_openai_provider_rejects_empty_prompts(system_prompt, user_prompt):
    provider = OpenAIProvider(model="test-model", client=FakeClient())

    with pytest.raises(ValueError, match="prompts must not be empty"):
        provider.generate(system_prompt, user_prompt)


def test_openai_provider_rejects_empty_response():
    provider = OpenAIProvider(model="test-model", client=FakeClient("   "))

    with pytest.raises(RuntimeError, match="empty response"):
        provider.generate("System", "Question")


def test_create_provider_is_disabled_by_default(monkeypatch):
    monkeypatch.setattr(
        "app.modules.rag.llm.openai_provider.get_settings",
        lambda: Settings(
            database_url="sqlite:///:memory:",
            environment="test",
            llm_provider="disabled",
        ),
    )
    assert create_llm_provider() is None


def test_create_provider_rejects_unknown_provider(monkeypatch):
    monkeypatch.setattr(
        "app.modules.rag.llm.openai_provider.get_settings",
        lambda: Settings(
            database_url="sqlite:///:memory:",
            environment="test",
            llm_provider="unknown",
            llm_model_id="test-model",
        ),
    )

    with pytest.raises(LLMProviderError, match="unsupported"):
        create_llm_provider()


def test_openai_provider_maps_request_timeout_without_leaking_details():
    class TimeoutCompletions(FakeCompletions):
        def create(self, **kwargs):
            raise TimeoutError("sensitive provider details")

    client = SimpleNamespace(
        chat=SimpleNamespace(completions=TimeoutCompletions())
    )
    provider = OpenAIProvider(model="test-model", client=client)

    with pytest.raises(LLMTimeoutError, match="timed out") as error:
        provider.generate("System", "Question")

    assert "sensitive provider details" not in str(error.value)
