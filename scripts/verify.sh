#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
git diff --check HEAD
tracked_ignored=$(git ls-files -ci --exclude-standard)
if [[ -n "$tracked_ignored" ]]; then
    printf '追跡されている ignore 対象ファイルがあります:\n%s\n' "$tracked_ignored" >&2
    exit 1
fi

# --strict connects to Resonite. This profile's default check is offline.
resoloop validate content/main.json
resoloop skills sync . --check

uv run --no-project --python 3.14 --with pydantic --with pytest python -m pytest -q -p no:cacheprovider scripts/test_meshy.py
