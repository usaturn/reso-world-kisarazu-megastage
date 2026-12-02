# /// script
# requires-python = ">=3.14"
# dependencies = ["pydantic>=2"]
# ///
"""Meshy text-to-3D generator with a credit budget guard.

Credits cannot be refunded, so every check that can stop a request runs
before the first request is sent. The API key is read only from the
MESHY_API_KEY environment variable and is never printed or recorded.
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel

API = "https://api.meshy.ai/openapi"
ROOT = Path(__file__).resolve().parent.parent
BUDGET_PATH = ROOT / "assets/meshy/budget.json"
MODELS_PATH = ROOT / "assets/meshy/models.json"
LEDGER_PATH = ROOT / "assets/meshy/ledger.jsonl"
LOCAL_DIR = ROOT / "assets/local/meshy"

# meshy-7.1 Text to 3D (API price list, 2026-12).
PRICES = {"preview": 20, "refine": 10}
POLL_INTERVAL = 5.0
POLL_TIMEOUT = 1800.0
MAX_RATE_LIMIT_RETRIES = 2
MAX_RETRY_AFTER = 60.0


class Budget(BaseModel):
    cap: int
    target: int
    max_attempts: int


class ModelSpec(BaseModel):
    id: str
    purpose: str
    in_world: bool
    prompt: str
    ai_model: Literal["meshy-7.1"]
    texture_resolution: Literal["2k", "4k"]
    target_polycount: int
    size_m: tuple[float, float, float]


class LedgerEntry(BaseModel):
    spec_id: str
    attempt: int
    request: Literal["preview", "refine"]
    task_id: str | None
    estimated_credits: int
    consumed_credits: int | None
    status: str
    at: str


class BudgetError(Exception):
    """Raised before any request when the budget or attempt limit forbids it."""


class MeshyError(Exception):
    """A request failed or a task did not succeed."""


class MeshyClient(Protocol):
    def balance(self) -> int: ...
    def create_preview(self, spec: ModelSpec) -> str: ...
    def create_refine(self, preview_id: str, spec: ModelSpec) -> str: ...
    def get_task(self, request: str, task_id: str) -> dict[str, object]: ...


# --- ledger -----------------------------------------------------------------


def read_ledger(path: Path) -> list[LedgerEntry]:
    if not path.exists():
        return []
    return [LedgerEntry.model_validate_json(line) for line in path.read_text().splitlines() if line.strip()]


def append_entry(path: Path, entry: LedgerEntry) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(entry.model_dump_json() + "\n")
        f.flush()
        os.fsync(f.fileno())


def latest_per_request(entries: list[LedgerEntry]) -> list[LedgerEntry]:
    """A request is appended when created and again when it finishes. Keep the last one."""
    latest: dict[tuple[str, int, str], LedgerEntry] = {}
    for e in entries:
        latest[(e.spec_id, e.attempt, e.request)] = e
    return list(latest.values())


def spent(entries: list[LedgerEntry]) -> int:
    return sum(
        e.consumed_credits if e.consumed_credits is not None else e.estimated_credits
        for e in latest_per_request(entries)
    )


def attempts_of(entries: list[LedgerEntry], spec_id: str) -> int:
    return len({e.attempt for e in entries if e.spec_id == spec_id})


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


# --- generate ---------------------------------------------------------------


def generate(spec: ModelSpec, budget: Budget, ledger_path: Path, client: MeshyClient) -> list[LedgerEntry]:
    entries = read_ledger(ledger_path)
    total = sum(PRICES.values())
    if spent(entries) + total > budget.cap:
        raise BudgetError(f"cap {budget.cap} would be exceeded: spent {spent(entries)} + {total}")
    if attempts_of(entries, spec.id) >= budget.max_attempts:
        raise BudgetError(f"{spec.id} already used {budget.max_attempts} attempts")
    balance = client.balance()
    if balance < total:
        raise BudgetError(f"balance {balance} is below {total}")

    attempt = attempts_of(entries, spec.id) + 1
    done: list[LedgerEntry] = []

    def record(request: Literal["preview", "refine"], task_id: str | None, consumed: int | None, status: str) -> LedgerEntry:
        e = LedgerEntry(
            spec_id=spec.id,
            attempt=attempt,
            request=request,
            task_id=task_id,
            estimated_credits=PRICES[request],
            consumed_credits=consumed,
            status=status,
            at=now(),
        )
        append_entry(ledger_path, e)
        return e

    def run(request: Literal["preview", "refine"], task_id: str) -> bool:
        record(request, task_id, None, "CREATED")
        task = wait_for_task(client, request, task_id)
        status = str(task.get("status"))
        consumed = task.get("consumed_credits")
        done.append(record(request, task_id, consumed if isinstance(consumed, int) else None, status))
        return status == "SUCCEEDED"

    preview_id = client.create_preview(spec)
    if not run("preview", preview_id):
        raise MeshyError(f"preview task {preview_id} did not succeed")
    refine_id = client.create_refine(preview_id, spec)
    if not run("refine", refine_id):
        raise MeshyError(f"refine task {refine_id} did not succeed")
    return done


def wait_for_task(client: MeshyClient, request: str, task_id: str) -> dict[str, object]:
    deadline = time.monotonic() + POLL_TIMEOUT
    while True:
        task = client.get_task(request, task_id)
        if task.get("status") in ("SUCCEEDED", "FAILED", "CANCELED"):
            return task
        if time.monotonic() > deadline:
            raise MeshyError(f"task {task_id} did not finish in time")
        time.sleep(POLL_INTERVAL)


# --- HTTP client ------------------------------------------------------------


class HttpClient:
    def __init__(self) -> None:
        self._key = os.environ["MESHY_API_KEY"]

    def _call(self, method: str, path: str, body: dict[str, object] | None = None) -> dict[str, object]:
        data = json.dumps(body).encode() if body is not None else None
        for retry in range(MAX_RATE_LIMIT_RETRIES + 1):
            req = urllib.request.Request(
                f"{API}{path}",
                data=data,
                method=method,
                headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=60) as res:
                    return json.loads(res.read())
            except urllib.error.HTTPError as e:
                if e.code == 429 and retry < MAX_RATE_LIMIT_RETRIES:
                    try:
                        wait = float(e.headers.get("Retry-After", "2"))
                    except ValueError:
                        wait = 2.0
                    time.sleep(min(max(wait, 0.0), MAX_RETRY_AFTER))
                    continue
                raise MeshyError(f"{method} {path} failed with HTTP {e.code}") from None
            except urllib.error.URLError as e:
                raise MeshyError(f"{method} {path} failed: {type(e.reason).__name__}") from None
        raise MeshyError(f"{method} {path} failed")  # pragma: no cover

    def balance(self) -> int:
        value = self._call("GET", "/v1/balance").get("balance")
        if not isinstance(value, int):
            raise MeshyError("balance response has no integer balance")
        return value

    def _create(self, body: dict[str, object]) -> str:
        task_id = self._call("POST", "/v2/text-to-3d", body).get("result")
        if not isinstance(task_id, str):
            raise MeshyError("create response has no task id")
        return task_id

    def create_preview(self, spec: ModelSpec) -> str:
        return self._create(
            {
                "mode": "preview",
                "prompt": spec.prompt,
                "ai_model": spec.ai_model,
                "should_remesh": True,
                "target_polycount": spec.target_polycount,
                "target_formats": ["glb"],
            }
        )

    def create_refine(self, preview_id: str, spec: ModelSpec) -> str:
        # ai_model is omitted: the refine follows the preview's model (the docs list only meshy-7 and older for refine).
        return self._create(
            {
                "mode": "refine",
                "preview_task_id": preview_id,
                "enable_pbr": True,
                "texture_resolution": spec.texture_resolution,
                "remove_lighting": True,
                "target_formats": ["glb"],
            }
        )

    def get_task(self, request: str, task_id: str) -> dict[str, object]:
        return self._call("GET", f"/v2/text-to-3d/{task_id}")


# --- fetch ------------------------------------------------------------------


def download(url: str, dest: Path) -> None:
    # The asset host is not Meshy's API: never send the API key there.
    tmp = dest.with_name(dest.name + ".part")
    with urllib.request.urlopen(url, timeout=120) as res:
        tmp.write_bytes(res.read())
    tmp.replace(dest)


def asset_urls(task: dict[str, object]) -> dict[str, str]:
    urls: dict[str, str] = {}
    model_urls = task.get("model_urls")
    if isinstance(model_urls, dict) and isinstance(model_urls.get("glb"), str):
        urls["model.glb"] = model_urls["glb"]
    textures = task.get("texture_urls")
    if isinstance(textures, list) and textures and isinstance(textures[0], dict):
        for name in ("base_color", "metallic", "roughness", "normal"):
            value = textures[0].get(name)
            if isinstance(value, str):
                urls[f"{name}.png"] = value
    return urls


def fetch(spec_id: str, attempt: int, ledger_path: Path, client: MeshyClient, out_root: Path) -> Path:
    refine = [
        e
        for e in latest_per_request(read_ledger(ledger_path))
        if e.spec_id == spec_id and e.attempt == attempt and e.request == "refine" and e.status == "SUCCEEDED"
    ]
    if not refine or refine[0].task_id is None:
        raise MeshyError(f"no succeeded refine task for {spec_id} attempt {attempt}")
    task_id = refine[0].task_id
    out = out_root / spec_id / f"a{attempt}"
    out.mkdir(parents=True, exist_ok=True)
    task = client.get_task("refine", task_id)
    for name, url in asset_urls(task).items():
        try:
            download(url, out / name)
        except (urllib.error.HTTPError, urllib.error.URLError):
            # The signed URL may have expired: ask for a new one and retry once.
            fresh = asset_urls(client.get_task("refine", task_id)).get(name)
            if fresh is None:
                raise MeshyError(f"{name} is no longer available") from None
            try:
                download(fresh, out / name)
            except (urllib.error.HTTPError, urllib.error.URLError):
                raise MeshyError(f"{name} could not be downloaded") from None
    return out


# --- commands ---------------------------------------------------------------


def load_budget() -> Budget:
    return Budget.model_validate_json(BUDGET_PATH.read_text())


def load_spec(spec_id: str) -> ModelSpec:
    for raw in json.loads(MODELS_PATH.read_text()):
        if raw.get("id") == spec_id:
            return ModelSpec.model_validate(raw)
    raise SystemExit(f"unknown spec id: {spec_id}")


def cmd_plan() -> None:
    budget = load_budget()
    entries = read_ledger(LEDGER_PATH)
    used = spent(entries)
    print(f"spent {used} / cap {budget.cap} (target {budget.target}); remaining {budget.cap - used}")
    for raw in json.loads(MODELS_PATH.read_text()):
        n = attempts_of(entries, raw["id"])
        print(f"  {raw['id']}: {n} / {budget.max_attempts} attempts")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("balance")
    sub.add_parser("plan")
    gen = sub.add_parser("generate")
    gen.add_argument("spec_id")
    fe = sub.add_parser("fetch")
    fe.add_argument("spec_id")
    fe.add_argument("attempt", type=int)
    args = parser.parse_args(argv)

    if args.command == "plan":
        cmd_plan()
        return 0
    if "MESHY_API_KEY" not in os.environ:
        print("MESHY_API_KEY is not set", file=sys.stderr)
        return 2
    client = HttpClient()
    try:
        if args.command == "balance":
            print(client.balance())
        elif args.command == "generate":
            for e in generate(load_spec(args.spec_id), load_budget(), LEDGER_PATH, client):
                print(f"{e.request} {e.task_id} {e.status} consumed={e.consumed_credits}")
        else:
            print(fetch(args.spec_id, args.attempt, LEDGER_PATH, client, LOCAL_DIR))
    except (BudgetError, MeshyError) as e:
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
