"""Provider tests: verify NEBULA's generic Message/Tool shapes translate correctly to and
from Gemini's API format, and that error/retry handling behaves — all with httpx mocked, so
these run offline and never touch a real API key or quota."""

import json

import httpx
import pytest

from app.ai.providers.base import Message, Tool, ToolParameter
from app.ai.providers.errors import ProviderAuthError, ProviderRateLimitError
from app.ai.providers.gemini_provider import GeminiProvider


def _sse_body(*chunks: dict) -> bytes:
    lines = [f"data: {json.dumps(chunk)}\n\n" for chunk in chunks]
    return "".join(lines).encode()


@pytest.mark.asyncio
async def test_generate_yields_text_chunks(monkeypatch):
    provider = GeminiProvider()
    provider._api_key = "fake-key-for-test"

    chunk = {"candidates": [{"content": {"parts": [{"text": "Hello there"}]}}]}

    class _FakeResponse:
        status_code = 200

        async def aiter_lines(self):
            for line in _sse_body(chunk).decode().split("\n"):
                yield line

        async def aread(self):
            return b""

    class _FakeStream:
        async def __aenter__(self):
            return _FakeResponse()

        async def __aexit__(self, *args):
            return False

    class _FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            return _FakeStream()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: _FakeClient())

    texts = []
    async for result in provider.generate([Message(role="user", content="hi")], "system prompt"):
        if result.text:
            texts.append(result.text)

    assert "Hello there" in texts


@pytest.mark.asyncio
async def test_generate_raises_clear_error_without_api_key():
    provider = GeminiProvider()
    provider._api_key = ""

    with pytest.raises(ProviderAuthError, match="GEMINI_API_KEY is not set"):
        async for _ in provider.generate([Message(role="user", content="hi")], "prompt"):
            pass


def test_tool_translation_to_gemini_format():
    provider = GeminiProvider()
    tools = [
        Tool(
            name="save_memory",
            description="Save a fact",
            parameters=[
                ToolParameter(name="content", type="string", description="the fact"),
                ToolParameter(
                    name="category", type="string", description="kind", enum=["fact", "goal"]
                ),
            ],
        )
    ]

    translated = provider._to_gemini_tools(tools)

    assert translated is not None
    declaration = translated[0]["functionDeclarations"][0]
    assert declaration["name"] == "save_memory"
    assert "content" in declaration["parameters"]["properties"]
    assert declaration["parameters"]["properties"]["category"]["enum"] == ["fact", "goal"]
    assert "content" in declaration["parameters"]["required"]


def test_message_translation_maps_assistant_to_model_role():
    provider = GeminiProvider()
    messages = [
        Message(role="user", content="hi"),
        Message(role="assistant", content="hello"),
    ]

    contents = provider._to_gemini_contents(messages)

    assert contents[0]["role"] == "user"
    assert contents[1]["role"] == "model"  # Gemini's naming, not NEBULA's


@pytest.mark.asyncio
async def test_rate_limit_retries_then_succeeds(monkeypatch):
    """A 429 should be retried (with backoff) and succeed on a later attempt, not surface
    as a failure to the caller — this is the P0 gap the audit flagged as missing."""
    provider = GeminiProvider()
    provider._api_key = "fake-key-for-test"
    provider._max_retries = 2

    async def _no_sleep(*args, **kwargs):
        return None

    monkeypatch.setattr("app.ai.providers.gemini_provider.asyncio.sleep", _no_sleep)

    call_count = {"n": 0}
    success_chunk = {"candidates": [{"content": {"parts": [{"text": "recovered"}]}}]}

    class _FakeResponse:
        def __init__(self, status_code):
            self.status_code = status_code

        async def aiter_lines(self):
            for line in _sse_body(success_chunk).decode().split("\n"):
                yield line

        async def aread(self):
            return b'{"error": "rate limited"}'

    class _FakeStream:
        def __init__(self, status_code):
            self._status_code = status_code

        async def __aenter__(self):
            return _FakeResponse(self._status_code)

        async def __aexit__(self, *args):
            return False

    class _FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            call_count["n"] += 1
            # First call: 429. Second call: success.
            status = 429 if call_count["n"] == 1 else 200
            return _FakeStream(status)

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: _FakeClient())

    texts = []
    async for result in provider.generate([Message(role="user", content="hi")], "system prompt"):
        if result.text:
            texts.append(result.text)

    assert call_count["n"] == 2
    assert "recovered" in texts


@pytest.mark.asyncio
async def test_rate_limit_exhausts_retries_and_raises(monkeypatch):
    provider = GeminiProvider()
    provider._api_key = "fake-key-for-test"
    provider._max_retries = 1

    async def _no_sleep(*args, **kwargs):
        return None

    monkeypatch.setattr("app.ai.providers.gemini_provider.asyncio.sleep", _no_sleep)

    class _FakeResponse:
        status_code = 429

        async def aread(self):
            return b'{"error": "always rate limited"}'

    class _FakeStream:
        async def __aenter__(self):
            return _FakeResponse()

        async def __aexit__(self, *args):
            return False

    class _FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            return _FakeStream()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: _FakeClient())

    with pytest.raises(ProviderRateLimitError):
        async for _ in provider.generate([Message(role="user", content="hi")], "prompt"):
            pass


@pytest.mark.asyncio
async def test_health_check_false_without_api_key():
    provider = GeminiProvider()
    provider._api_key = ""
    assert await provider.health_check() is False
