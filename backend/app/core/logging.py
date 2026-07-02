"""Structured logging setup. Uses stdlib logging with a formatter that includes context
fields (event, provider, latency_ms, etc.) via `extra=`, rather than string-concatenated
messages — the point is that logs are greppable/parseable in a real log aggregator."""

import logging
import sys

_CONFIGURED = False


class _ContextFormatter(logging.Formatter):
    """Renders `extra` fields inline as key=value pairs, since stdlib logging drops them
    from the default format string otherwise."""

    _STANDARD_KEYS = set(logging.LogRecord("", 0, "", 0, "", None, None).__dict__.keys())

    def format(self, record: logging.LogRecord) -> str:
        base = super().format(record)
        extras = {
            k: v for k, v in record.__dict__.items() if k not in self._STANDARD_KEYS and k != "message"
        }
        if extras:
            extra_str = " ".join(f"{k}={v!r}" for k, v in extras.items())
            return f"{base} | {extra_str}"
        return base


def configure_logging(level: int = logging.INFO) -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        _ContextFormatter("%(asctime)s %(levelname)-8s %(name)s: %(message)s")
    )
    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(handler)
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    configure_logging()
    return logging.getLogger(name)
