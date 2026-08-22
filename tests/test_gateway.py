from app.schemas.chat import ChatMessage, ChatRequest
from app.services.usage import estimate_tokens
from app.services.router import ProviderRouter
from app.providers.mock import MockProvider


def test_token_estimate_is_non_zero():
    assert estimate_tokens("hello") == 2


def test_router_can_reverse_first_two_providers():
    router = ProviderRouter([MockProvider("a"), MockProvider("b")])
    assert [p.name for p in router.ordered("fallback-first")] == ["b", "a"]


def test_chat_request_defaults_to_non_streaming():
    request = ChatRequest(messages=[ChatMessage(role="user", content="hello")])
    assert request.stream is False
