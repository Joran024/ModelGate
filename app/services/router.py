from app.core.config import settings
from app.providers.base import ChatProvider
from app.providers.mock import MockProvider
from app.providers.openai_compatible import OpenAICompatibleProvider


def _external_provider(
    name: str,
    base_url: str,
    api_key: str,
    model: str,
) -> ChatProvider | None:
    if not base_url or not model:
        return None
    return OpenAICompatibleProvider(name, base_url, api_key, model)


def build_providers() -> list[ChatProvider]:
    providers = [
        _external_provider(
            "provider-a",
            settings.provider_a_base_url,
            settings.provider_a_api_key,
            settings.provider_a_model,
        ),
        _external_provider(
            "provider-b",
            settings.provider_b_base_url,
            settings.provider_b_api_key,
            settings.provider_b_model,
        ),
    ]
    configured = [provider for provider in providers if provider is not None]
    if configured:
        return configured
    return [MockProvider("mock-primary"), MockProvider("mock-fallback")]


class ProviderRouter:
    def __init__(self, providers: list[ChatProvider] | None = None):
        self.providers = providers or build_providers()

    def ordered(self, requested_model: str) -> list[ChatProvider]:
        if requested_model == "fallback-first" and len(self.providers) > 1:
            return [self.providers[1], self.providers[0], *self.providers[2:]]
        return self.providers
