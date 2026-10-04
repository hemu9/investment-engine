"""A separate-process extraction caller for the F3 concurrency regression.

Run as `python -m tests.evaluation.corpus_v2.concurrency_worker <store_root>
<calls_file> <result_file> <start_at_epoch>`. The worker waits until
`start_at_epoch`, then extracts one fixed document through a slow scripted
provider. The provider appends one line to `calls_file` per provider call."""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_004,
    ProviderOutcome,
    ProviderResult,
    extract_document,
)
from investment_engine.evaluation.corpus_v2.records import RecordStore

DOCUMENT = "ACME REPORTS FOURTH QUARTER RESULTS. Fourth quarter orders were up 12% year over year."
ITEM = {
    "metric_type": "ORDERS", "value_kind": "RATE_OF_CHANGE", "unit": "PERCENT", "comparison_basis": "YOY",
    "period_scope": "QUARTER", "scope": "CONSOLIDATED", "stated_numeral": "12", "scale": "NONE", "value": 12,
    "direction": "INCREASE", "quote": "Fourth quarter orders were up 12% year over year.",
}


class SlowCountingProvider:
    provider_id = "slow-counting-test-provider"

    def __init__(self, calls_file: Path, delay_seconds: float) -> None:
        self._calls_file = calls_file
        self._delay = delay_seconds

    def call(self, request):
        fd = os.open(self._calls_file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, f"{os.getpid()}\n".encode())
        finally:
            os.close(fd)
        time.sleep(self._delay)
        return ProviderResult(outcome=ProviderOutcome.RESPONSE, raw_response={
            "id": "msg_test", "model": EXTRACTOR_CONFIG_004.model_id, "stop_reason": "end_turn",
            "content": [{"type": "text", "text": json.dumps({"developments": [ITEM]})}],
            "usage": {"input_tokens": 10, "output_tokens": 5},
        })


def main(argv: list[str]) -> int:
    root, calls_file, result_file, start_at = Path(argv[0]), Path(argv[1]), Path(argv[2]), float(argv[3])
    while time.time() < start_at:
        time.sleep(0.005)
    outcome = extract_document(
        document_text=DOCUMENT, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004,
        provider=SlowCountingProvider(calls_file, 1.0), store=RecordStore(root),
        clock=lambda: dt.datetime.now(dt.timezone.utc), sleep=lambda seconds: None,
    )
    result_file.write_text(json.dumps({
        "status": outcome.status.value, "provider_calls_made": outcome.provider_calls_made,
        "replayed_terminal": outcome.replayed_terminal, "terminal_record_hash": outcome.terminal_record.record_hash,
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
