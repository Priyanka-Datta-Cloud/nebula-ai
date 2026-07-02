"""Concrete Provider for Google Gemini. Talks to the streamGenerateContent REST endpoint
directly over httpx (no SDK dependency) so the translation logic is fully visible here.
GEMINI_API_KEY is read from settings, never hardcoded. See docs/AI_CORE.md.

Hardening in this file (Phase 5):
- Retries with exponential backoff for retryable failures (timeout, 429, 5xx, connection
  errors) — but only before the stream has yielded any content. Once tokens have started
  streaming to the user, retrying would duplicate or corrupt output, so a mid-stream failure
  raises immediately instead. This is a deliberate tradeoff, not an oversight.
- Structured errors (see errors.py) so callers can distinguish "your key is wrong" from
  "Gemini is briefly overloaded, try again" from "something is actually broken".
- Structured logging of every attempt (latency, status, retry count) — no bare print/stringify.
- health_check() for a cheap, low-token liveness probe.
"""

import asyncio
import json
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.ai.providers.base import Message, Provider, ProviderChunk, Tool, ToolCall
from app.ai.providers.errors import (
    ProviderAuthError,
    ProviderRateLimitError,
    ProviderResponseError,
    ProviderTimeoutError,
    ProviderTransientError,
)
from app.core.config import get_settings
from app.core.logging import get_logger

_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

logger = get_logger("nebula.ai.gemini")


class GeminiProvider(Provider):
    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.gemini_api_key
        self._model = settings.gemini_model
        self._model_fast = settings.gemini_model_fast
        self._model_advanced = settings.gemini_model_advanced
        self._timeout = settings.gemini_timeout_seconds
        self._max_retries = settings.gemini_max_retries

    def _to_gemini_contents(self, messages: list[Message]) -> list[dict[str, Any]]:
        """Maps NEBULA's generic role/content shape onto Gemini's content format.
        Gemini uses "model" instead of "assistant", and tool results are a distinct
        "function" role carrying a functionResponse part rather than plain text."""
        contents: list[dict[str, Any]] = []
        for msg in messages:
            if msg.role == "user":
                contents.append({"role": "user", "parts": [{"text": msg.content}]})
            elif msg.role == "assistant":
                if msg.tool_call:
                    contents.append(
                        {
                            "role": "model",
                            "parts": [
                                {
                                    "functionCall": {
                                        "name": msg.tool_call.name,
                                        "args": msg.tool_call.arguments,
                                    }
                                }
                            ],
                        }
                    )
                else:
                    contents.append({"role": "model", "parts": [{"text": msg.content}]})
            elif msg.role == "tool":
                contents.append(
                    {
                        "role": "function",
                        "parts": [
                            {
                                "functionResponse": {
                                    "name": msg.tool_name,
                                    "response": {"result": msg.content},
                                }
                            }
                        ],
                    }
                )
        return contents

    def _to_gemini_tools(self, tools: list[Tool] | None) -> list[dict[str, Any]] | None:
        if not tools:
            return None
        declarations = []
        for tool in tools:
            properties = {}
            required = []
            for param in tool.parameters:
                schema: dict[str, Any] = {
                    "type": param.type.upper() if param.type != "string" else "STRING",
                    "description": param.description,
                }
                if param.type == "number":
                    schema["type"] = "NUMBER"
                elif param.type == "boolean":
                    schema["type"] = "BOOLEAN"
                if param.enum:
                    schema["enum"] = param.enum
                properties[param.name] = schema
                if param.required:
                    required.append(param.name)
            declarations.append(
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": {
                        "type": "OBJECT",
                        "properties": properties,
                        "required": required,
                    },
                }
            )
        return [{"functionDeclarations": declarations}]

    async def generate(
        self,
        messages: list[Message],
        system_prompt: str,
        tools: list[Tool] | None = None,
        model: str | None = None,
    ) -> AsyncIterator[ProviderChunk]:
        if not self._api_key:
            raise ProviderAuthError(
                "GEMINI_API_KEY is not set. Add it to backend/.env (see .env.example)."
            )

        active_model = model or self._model
        url = f"{_BASE_URL}/{active_model}:streamGenerateContent"
        body: dict[str, Any] = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": self._to_gemini_contents(messages),
        }
        gemini_tools = self._to_gemini_tools(tools)
        if gemini_tools:
            body["tools"] = gemini_tools

        params = {"key": self._api_key, "alt": "sse"}

        attempt = 0
        started_streaming = False

        while True:
            attempt += 1
            start = time.monotonic()
            try:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    async with client.stream("POST", url, params=params, json=body) as response:
                        if response.status_code != 200:
                            error_body = await response.aread()
                            self._raise_for_status(response.status_code, error_body)

                        async for line in response.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            payload = line[len("data:") :].strip()
                            if not payload:
                                continue
                            try:
                                chunk = json.loads(payload)
                            except json.JSONDecodeError as exc:
                                raise ProviderResponseError(
                                    f"Gemini returned malformed SSE payload: {exc}"
                                ) from exc
                            for parsed in self._parse_chunk(chunk):
                                started_streaming = True
                                yield parsed

                logger.info(
                    "gemini_generate_success",
                    extra={
                        "attempt": attempt,
                        "latency_ms": round((time.monotonic() - start) * 1000),
                        "model": active_model,
                    },
                )
                yield ProviderChunk(finished=True)
                return

            except (ProviderRateLimitError, ProviderTimeoutError, ProviderTransientError) as exc:
                latency_ms = round((time.monotonic() - start) * 1000)
                if started_streaming:
                    # Never retry after partial output has already reached the caller —
                    # a retry here would duplicate or corrupt what the user already sees.
                    logger.error(
                        "gemini_generate_failed_mid_stream",
                        extra={"attempt": attempt, "latency_ms": latency_ms, "error": str(exc)},
                    )
                    raise
                if attempt > self._max_retries:
                    logger.error(
                        "gemini_generate_exhausted_retries",
                        extra={"attempt": attempt, "latency_ms": latency_ms, "error": str(exc)},
                    )
                    raise
                backoff_seconds = min(2 ** (attempt - 1), 8)
                logger.warning(
                    "gemini_generate_retrying",
                    extra={
                        "attempt": attempt,
                        "latency_ms": latency_ms,
                        "error": str(exc),
                        "backoff_seconds": backoff_seconds,
                    },
                )
                await asyncio.sleep(backoff_seconds)
                continue

            except httpx.TimeoutException as exc:
                if started_streaming or attempt > self._max_retries:
                    raise ProviderTimeoutError(f"Gemini request timed out: {exc}") from exc
                await asyncio.sleep(min(2 ** (attempt - 1), 8))
                continue

            except httpx.ConnectError as exc:
                if started_streaming or attempt > self._max_retries:
                    raise ProviderTransientError(f"Could not connect to Gemini: {exc}") from exc
                await asyncio.sleep(min(2 ** (attempt - 1), 8))
                continue

    def _raise_for_status(self, status_code: int, error_body: bytes) -> None:
        body_text = error_body.decode(errors="replace")
        if status_code == 401 or status_code == 403:
            raise ProviderAuthError(f"Gemini rejected the API key ({status_code}): {body_text}")
        if status_code == 429:
            raise ProviderRateLimitError(f"Gemini rate limit hit (429): {body_text}")
        if status_code in _RETRYABLE_STATUS_CODES:
            raise ProviderTransientError(f"Gemini transient error ({status_code}): {body_text}")
        raise ProviderResponseError(f"Gemini API error {status_code}: {body_text}")

    def _parse_chunk(self, chunk: dict[str, Any]) -> list[ProviderChunk]:
        results: list[ProviderChunk] = []
        candidates = chunk.get("candidates") or []
        if not candidates:
            return results
        parts = candidates[0].get("content", {}).get("parts", [])
        for part in parts:
            if "text" in part:
                results.append(ProviderChunk(text=part["text"]))
            elif "functionCall" in part:
                fc = part["functionCall"]
                results.append(
                    ProviderChunk(
                        tool_call=ToolCall(name=fc["name"], arguments=fc.get("args", {}))
                    )
                )
        return results

    def model_for_tier(self, tier: str) -> str:
        """Maps an abstract capability tier to a real, currently-available Gemini model
        name. Used by ai/model_router.py — see docs/AI_CORE.md "Intelligence routing"."""
        if tier == "fast":
            return self._model_fast
        if tier == "advanced":
            return self._model_advanced
        return self._model

    async def health_check(self) -> bool:
        """Cheap liveness probe: lists available models rather than generating content, so it
        costs no generation tokens. Returns False on any failure rather than raising — callers
        (e.g. a future /health endpoint) want a boolean, not an exception to handle."""
        if not self._api_key:
            return False
        url = f"{_BASE_URL}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url, params={"key": self._api_key})
                return response.status_code == 200
        except httpx.HTTPError:
            return False
