"""The live provider for the frozen Corpus V2 extractor: one Messages API
request through the official Anthropic SDK, nothing else.

- **SDK.** Imported lazily, so the engine and its test suite never depend on
  it. The installed version must equal `FROZEN_ANTHROPIC_SDK_VERSION`; a
  different SDK could serialize the frozen request differently.
- **Retries.** The client is built with `max_retries=0`: the frozen attempt
  policy in `extraction.extract_document` is the only retry policy, and
  every attempt it makes is recorded.
- **Credentials.** Resolved by the SDK from the environment. Nothing here
  reads, logs or records the key.
- **Fallbacks.** Server-side fallbacks are deliberately not enabled: they
  would substitute a different model, and the extractor's model is pinned.

**Outcome mapping (-004).**

| Situation | Outcome |
|---|---|
| No connection could be established | `NOT_SENT` |
| Credentials refused (HTTP 401/403) | `NOT_SENT` |
| Any other connection failure or timeout (may have reached the provider) | `TRANSPORT_ERROR` |
| Any other HTTP status | `HTTP_ERROR` |

A `NOT_SENT` request consumes no document's attempt budget and aborts the
run, because it says nothing about the document.

"No connection could be established" is detected from the SDK's own HTTP
library. SDK 1.11.0 raises `APIConnectionError` caused by
`httpx2.ConnectError` (or `ConnectTimeout`). Earlier SDKs used `httpx`, so
both libraries are checked, whichever is installed. -004 corrects an earlier
version that checked only `httpx`, which this SDK does not install, and so
counted every refused connection against the budget.

**Primary use (-004 F8).** `_frozen_provider()` is the only constructor
`extraction.primary_extract_document` uses: the frozen class, the frozen SDK
version and the default configuration. No caller can pass a provider into a
primary extraction."""

from __future__ import annotations

import importlib
from typing import Optional

from investment_engine.evaluation.corpus_v2.extraction import ProviderOutcome, ProviderRequest, ProviderResult

__all__ = ["FROZEN_ANTHROPIC_SDK_VERSION", "AnthropicMessagesProvider", "provider_id_for", "connect_error_types"]

FROZEN_ANTHROPIC_SDK_VERSION = "1.11.0"


def provider_id_for(sdk_version: str) -> str:
    return f"anthropic-python-sdk-{sdk_version}-messages"


class AnthropicMessagesProvider:
    def __init__(self, *, timeout_seconds: float = 600.0, required_sdk_version: Optional[str] = FROZEN_ANTHROPIC_SDK_VERSION) -> None:
        import anthropic  # lazy: only live extraction needs the SDK

        if required_sdk_version is not None and anthropic.__version__ != required_sdk_version:
            raise RuntimeError(
                f"the installed Anthropic SDK is {anthropic.__version__}, but the frozen extractor requires "
                f"{required_sdk_version}"
            )
        self._anthropic = anthropic
        self._client = anthropic.Anthropic(max_retries=0, timeout=timeout_seconds)
        self.provider_id = provider_id_for(anthropic.__version__)

    def call(self, request: ProviderRequest) -> ProviderResult:
        anthropic = self._anthropic
        try:
            message = self._client.messages.create(
                model=request.model,
                max_tokens=request.max_tokens,
                system=request.system,
                messages=[{"role": "user", "content": request.user_text}],
                thinking=dict(request.thinking),
                output_config={
                    "effort": request.effort,
                    "format": {"type": "json_schema", "schema": dict(request.response_schema)},
                },
            )
        except anthropic.APIConnectionError as exc:  # includes timeouts
            outcome = ProviderOutcome.NOT_SENT if _connection_never_established(exc) else ProviderOutcome.TRANSPORT_ERROR
            return ProviderResult(outcome=outcome, error_message=type(exc).__name__)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as exc:
            return ProviderResult(
                outcome=ProviderOutcome.NOT_SENT, http_status=exc.status_code,
                error_message=f"{type(exc).__name__}: HTTP {exc.status_code}",
            )
        except anthropic.APIStatusError as exc:
            return ProviderResult(
                outcome=ProviderOutcome.HTTP_ERROR, http_status=exc.status_code,
                error_message=f"{type(exc).__name__}: HTTP {exc.status_code}",
                retry_after_seconds=_retry_after(exc),
            )
        return ProviderResult(outcome=ProviderOutcome.RESPONSE, raw_response=message.to_dict())


def connect_error_types() -> tuple[type, ...]:
    """The connect-failure exception classes of whichever HTTP library the
    installed SDK uses (`httpx2` for SDK 1.11.0; `httpx` for older SDKs)."""
    found: list[type] = []
    for module_name in ("httpx2", "httpx"):
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        found.extend(getattr(module, name) for name in ("ConnectError", "ConnectTimeout") if hasattr(module, name))
    return tuple(found)


def _connection_never_established(exc: BaseException) -> bool:
    types = connect_error_types()
    return bool(types) and isinstance(exc.__cause__, types)


def _frozen_provider() -> "AnthropicMessagesProvider":
    """The only provider a primary extraction ever uses."""
    return AnthropicMessagesProvider()


def _retry_after(exc) -> Optional[float]:
    try:
        value = exc.response.headers.get("retry-after")
        return float(value) if value is not None else None
    except (AttributeError, TypeError, ValueError):
        return None
