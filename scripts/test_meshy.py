# /// script
# requires-python = ">=3.14"
# dependencies = ["pydantic>=2", "pytest"]
# ///
"""Meshy budget guard: nothing may be requested when the cap would be exceeded."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from meshy import Budget, BudgetError, LedgerEntry, ModelSpec, generate


def write_entries(path: Path, entries: list[LedgerEntry]) -> None:
    path.write_text("".join(e.model_dump_json() + "\n" for e in entries))


def entry(spec_id: str, consumed: int) -> LedgerEntry:
    return LedgerEntry(
        spec_id=spec_id,
        attempt=1,
        request="refine",
        task_id="t",
        estimated_credits=consumed,
        consumed_credits=consumed,
        status="SUCCEEDED",
        at="2026-12-02T00:00:00+00:00",
    )


def spec(id: str) -> ModelSpec:
    return ModelSpec(
        id=id,
        purpose="test",
        in_world=True,
        prompt="a light",
        ai_model="meshy-7.1",
        texture_resolution="2k",
        target_polycount=20000,
        size_m=(0.6, 0.9, 0.6),
    )


class FakeClient:
    def __init__(self, balance: int) -> None:
        self._balance = balance
        self.created: list[str] = []

    def balance(self) -> int:
        return self._balance

    def create_preview(self, spec: ModelSpec) -> str:
        self.created.append("preview")
        return "p"

    def create_refine(self, preview_id: str, spec: ModelSpec) -> str:
        self.created.append("refine")
        return "r"

    def get_task(self, request: str, task_id: str) -> dict[str, object]:
        return {"status": "SUCCEEDED", "consumed_credits": 0}


def test_generate_stops_before_any_request_when_cap_would_be_exceeded(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    write_entries(ledger, [entry(spec_id="other", consumed=1980)])
    before = ledger.read_text()
    client = FakeClient(balance=5000)
    with pytest.raises(BudgetError):
        generate(spec(id="movinghead"), Budget(cap=2000, target=1500, max_attempts=3), ledger, client)
    assert client.created == []
    assert ledger.read_text() == before
