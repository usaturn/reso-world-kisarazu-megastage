"""Turn a bundle's model.apply.json into a fragment that content/main.json can include.

Usage:
    uv run --no-project python scripts/bundle_fragment.py <bundle_dir> --prefix <p> [--prototype]

Writes <bundle_dir>/fragment.json. The ownership, schemaVersion and root slot
are dropped; every Slot, Component and asset key gets the prefix "<p>-".
Without --prototype the children are grouped under one Slot named <p>.
With --prototype the subtrees that hold a MeshRenderer become a prototype named
<p> (parameters: key, name, position, rotation), and everything else (texture
and material providers) is written once as the Slot "<p>-providers", so many
instances share one mesh and one material.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REF = re.compile(r"^(\$(?:asset|component|slot|member|slot-member):)([^.]+)(.*)$")


def walk_keys(node: dict[str, Any], out: set[str]) -> None:
    key = node.get("slot", {}).get("key")
    if key:
        out.add(key)
    for comp in node.get("components", []):
        if comp.get("key"):
            out.add(comp["key"])
    for child in node.get("children", []):
        walk_keys(child, out)


def has_renderer(node: dict[str, Any]) -> bool:
    if any(c.get("type") == "FrooxEngine.MeshRenderer" for c in node.get("components", [])):
        return True
    return any(has_renderer(c) for c in node.get("children", []))


def rename(value: Any, key_map: dict[str, str], asset_map: dict[str, str]) -> Any:
    """Rewrite keys and $-references everywhere in a JSON value.

    Asset keys live in their own namespace (a mesh asset and its StaticMesh
    Component may share one key), so "$asset:" references use asset_map.
    """
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k == "key" and isinstance(v, str) and v in key_map:
                out[k] = key_map[v]
            else:
                out[k] = rename(v, key_map, asset_map)
        return out
    if isinstance(value, list):
        return [rename(v, key_map, asset_map) for v in value]
    if isinstance(value, str):
        m = REF.match(value)
        if m:
            names = asset_map if m.group(1) == "$asset:" else key_map
            if m.group(2) in names:
                return f"{m.group(1)}{names[m.group(2)]}{m.group(3)}"
    return value


def find_content_root(bundle_dir: Path) -> Path:
    """Asset sources are read relative to the entry file (main.json), not the include."""
    for parent in bundle_dir.resolve().parents:
        if (parent / "main.json").is_file():
            return parent
    raise SystemExit("no main.json found above the bundle directory")


def build(doc: dict[str, Any], prefix: str, prototype: bool, source_dir: str) -> dict[str, Any]:
    children: list[dict[str, Any]] = doc.get("children", [])
    root_components = doc.get("components", [])
    asset_keys = set(doc.get("assets", {}))
    shared = [c for c in children if not has_renderer(c)] if prototype else children
    inst = [c for c in children if has_renderer(c)] if prototype else []

    shared_keys: set[str] = set()
    for c in shared:
        walk_keys(c, shared_keys)
    inst_keys: set[str] = set()
    for c in inst:
        walk_keys(c, inst_keys)
    # Root Components follow the ${key}-... parameter only inside a prototype instance.
    root_keys = shared_keys if not prototype else inst_keys
    for c in root_components:
        if c.get("key"):
            root_keys.add(c["key"])
    clash = shared_keys & inst_keys
    if clash:
        raise SystemExit(f"keys shared between provider and instance parts: {sorted(clash)}")

    key_map = {k: f"{prefix}-{k}" for k in shared_keys}
    key_map.update({k: f"${{key}}-{k}" for k in inst_keys})
    asset_map = {k: f"{prefix}-{k}" for k in asset_keys}

    assets = {
        f"{prefix}-{k}": {**v, "source": f"{source_dir}/{v['source']}"} for k, v in doc.get("assets", {}).items()
    }
    fragment: dict[str, Any] = {"assets": assets}

    object_root = {"key": f"{prefix}-root", "type": "FrooxEngine.ObjectRoot"}
    if prototype:
        template: dict[str, Any] = {
            "slot": {
                "key": "${key}",
                "name": "${name}",
                "position": "${position}",
                "rotation": "${rotation}",
            },
            "components": [
                {**object_root, "key": "${key}-root"},
                *[rename(c, key_map, asset_map) for c in root_components],
            ],
            "children": [rename(c, key_map, asset_map) for c in inst],
        }
        fragment["prototypes"] = {prefix: template}
        fragment["children"] = [
            {"slot": {"key": f"{prefix}-providers", "name": f"{prefix}-providers"}, "children": [rename(c, key_map, asset_map) for c in shared]}
        ]
    else:
        fragment["children"] = [
            {
                "slot": {"key": prefix, "name": prefix},
                "components": [object_root, *[rename(c, key_map, asset_map) for c in root_components]],
                "children": [rename(c, key_map, asset_map) for c in children],
            }
        ]
    return fragment


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bundle_dir", type=Path)
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--prototype", action="store_true")
    args = parser.parse_args()

    source = args.bundle_dir / "model.apply.json"
    doc = json.loads(source.read_text(encoding="utf-8"))
    source_dir = args.bundle_dir.resolve().relative_to(find_content_root(args.bundle_dir)).as_posix()
    fragment = build(doc, args.prefix, args.prototype, source_dir)
    target = args.bundle_dir / "fragment.json"
    target.write_text(json.dumps(fragment, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {target}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
