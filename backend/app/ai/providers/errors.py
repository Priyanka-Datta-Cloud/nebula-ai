"""Provider error hierarchy. Distinguishes retryable failures (timeout, rate limit, transient
5xx) from non-retryable ones (bad API key, invalid request) so `AIRouter` and the chat route
can react appropriately instead of treating every failure identically. See docs/AI_CORE.md."""


class ProviderError(Exception):
    """Base class for all provider failures. Callers catch this to sanitize errors before
    they reach the client — see docs/SECURITY.md on never forwarding raw provider errors."""


class ProviderAuthError(ProviderError):
    """API key missing or rejected. Not retryable — retrying won't fix a bad key."""


class ProviderRateLimitError(ProviderError):
    """429 from the provider. Retryable with backoff."""


class ProviderTimeoutError(ProviderError):
    """Request exceeded the configured timeout. Retryable."""


class ProviderTransientError(ProviderError):
    """5xx or connection-level failure. Retryable."""


class ProviderResponseError(ProviderError):
    """Provider returned 2xx but the response body was malformed/unexpected. Not retryable —
    a retry would get the same malformed response."""
