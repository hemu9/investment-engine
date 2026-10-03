"""The live provider for the frozen Corpus V2 extractor: one Messages API
request through the official Anthropic SDK, nothing else.

The SDK is imported lazily, so the engine and its test suite never depend
on it. The client is built with `max_retries=0`: the frozen retry rule in
`extraction.extract_document` is the only retry policy, and every attempt
it makes is recorded. Credentials are resolved by the SDK from the
environment; nothing here reads, logs, or records the key. Server-side
fallbacks are deliberately not enabled: they would substitute a different
model, and the extractor's model is pinned."""

from __future__ import annotations

from typing import Optional

from investment_engine.evaluation.corpus_v2.extraction import ProviderOutcome, ProviderRequest, ProviderResult

__all__ = ["AnthropicMessagesProvider"]


class AnthropicMessagesProvider:
    def __init__(self, *, timeout_seconds: float = 600.0) -> None:
        import anthropic  # lazy: only live extraction needs the SDK

        self._anthropic = anthropic
        self._client = anthropic.Anthropic(max_retries=0, timeout=timeout_seconds)
        self.provider_id = f"anthropic-python-sdk-{anthropic.__version__}-messages"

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
            return ProviderResult(outcome=ProviderOutcome.TRANSPORT_ERROR, error_message=type(exc).__name__)
        except anthropic.APIStatusError as exc:
            return ProviderResult(
                outcome=ProviderOutcome.HTTP_ERROR, http_status=exc.status_code,
                error_message=f"{type(exc).__name__}: HTTP {exc.status_code}",
                retry_after_seconds=_retry_after(exc),
            )
        return ProviderResult(outcome=ProviderOutcome.RESPONSE, raw_response=message.to_dict())


def _retry_after(exc) -> Optional[float]:
    try:
        value = exc.response.headers.get("retry-after")
        return float(value) if value is not None else None
    except (AttributeError, TypeError, ValueError):
        return None
