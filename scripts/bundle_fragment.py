"""Turn a bundle's model.apply.json into a fragment that content/main.json can include.

Usage:
    uv run --no-project python scripts/bundle_fragment.py <bundle_dir> --prefix <p> [--prototype]
        [--material NAME=KEY ...] [--relative-report] [--name-key REGEX]

Writes <bundle_dir>/fragment.json. The ownership, schemaVersion and root slot
are dropped; every Slot, Component and asset key gets the prefix "<p>-".
Without --prototype the children are grouped under one Slot named <p>.
With --prototype the subtrees that hold a MeshRenderer become a prototype named
<p> (parameters: key, name, position, rotation), and everything else (texture
and material providers) is written once as the Slot "<p>-providers", so many
instances share one mesh and one material.

--material NAME=KEY (repeatable) swaps a Blender material for a material
Component that the including file defines. NAME is the Blender material name;
the export names its Component "mat_material_<NAME>_<8 hex digits>". Every
"$component:" reference to it becomes "$component:KEY" (KEY gets no prefix), the
provider Slot of the material is dropped, and so are the texture provider Slots
and assets that only that material used. A provider-group Slot (such as
"Blender_Providers") that becomes empty because of this is dropped too. Without
exactly one matching material the script exits non-zero and writes nothing.

--relative-report rewrites the absolute paths in <bundle_dir>/report.json to
paths relative to the repository root (the parent of the directory that holds
main.json), keeping the one-line JSON form. An absolute path outside the root
makes the script exit non-zero without writing fragment.json or report.json.
Without this option report.json is neither read nor written.

--name-key REGEX (at most one) keeps frozen Slot keys. Every Slot whose name
fully matches REGEX (re.fullmatch, nested Slots included) gets its name as its
key, without "<p>-" or "${key}-", and the "$slot:" and "$slot-member:"
references to it follow. Component and asset keys are unchanged. The script
exits non-zero and writes nothing when REGEX is invalid, matches no Slot,
matches two Slots with the same name, or a matched name equals another key of
the fragment. With --prototype such a Slot has no "${key}-" part, so the
prototype can be placed only once.
"""

from __future__ import annotations

import argparse
import json
import os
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


def collect_slots(node: dict[str, Any], out: list[tuple[str, str]]) -> None:
    """Collect (key, name) of every Slot in the tree."""
    slot = node.get("slot", {})
    if slot.get("key"):
        out.append((slot["key"], slot.get("name", "")))
    for child in node.get("children", []):
        collect_slots(child, out)


def build(
    doc: dict[str, Any], prefix: str, prototype: bool, source_dir: str, name_key: re.Pattern[str] | None = None
) -> dict[str, Any]:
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

    if name_key is not None:
        slots: list[tuple[str, str]] = []
        for c in children:
            collect_slots(c, slots)
        matched = [(k, n) for k, n in slots if name_key.fullmatch(n)]
        if not matched:
            raise SystemExit(f"--name-key {name_key.pattern!r} matches no Slot name")
        names = [n for _, n in matched]
        duplicated = sorted({n for n in names if names.count(n) > 1})
        if duplicated:
            raise SystemExit(f"--name-key {name_key.pattern!r} matches several Slots with the same name: {duplicated}")
        matched_keys = {k for k, _ in matched}
        others = {v for k, v in key_map.items() if k not in matched_keys}
        others |= {f"{prefix}-root", f"{prefix}-providers", prefix, "${key}", "${key}-root"}
        clash_names = sorted(set(names) & others)
        if clash_names:
            raise SystemExit(f"--name-key names collide with other keys: {clash_names}")
        for k, n in matched:
            key_map[k] = n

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


def referenced_components(value: Any, out: set[str]) -> None:
    """Collect the keys of every "$component:" reference in a JSON value."""
    if isinstance(value, dict):
        for v in value.values():
            referenced_components(v, out)
    elif isinstance(value, list):
        for v in value:
            referenced_components(v, out)
    elif isinstance(value, str):
        m = REF.match(value)
        if m and m.group(1) == "$component:":
            out.add(m.group(2))


def referenced_assets(value: Any, out: set[str]) -> None:
    if isinstance(value, dict):
        for v in value.values():
            referenced_assets(v, out)
    elif isinstance(value, list):
        for v in value:
            referenced_assets(v, out)
    elif isinstance(value, str):
        m = REF.match(value)
        if m and m.group(1) == "$asset:":
            out.add(m.group(2))


def collect_components(node: dict[str, Any], out: list[dict[str, Any]]) -> None:
    out.extend(node.get("components", []))
    for child in node.get("children", []):
        collect_components(child, out)


def retarget(value: Any, old: str, new: str) -> Any:
    """Point every "$component:<old>" reference at "$component:<new>"."""
    if isinstance(value, dict):
        return {k: retarget(v, old, new) for k, v in value.items()}
    if isinstance(value, list):
        return [retarget(v, old, new) for v in value]
    if isinstance(value, str):
        m = REF.match(value)
        if m and m.group(1) == "$component:" and m.group(2) == old:
            return f"{m.group(1)}{new}{m.group(3)}"
    return value


def prune(node: dict[str, Any], removed: set[str]) -> dict[str, Any] | None:
    """Drop the Components in removed; drop Slots that this leaves empty."""
    had_content = bool(node.get("components") or node.get("children"))
    out = dict(node)
    if "components" in node:
        out["components"] = [c for c in node["components"] if c.get("key") not in removed]
    if "children" in node:
        out["children"] = [k for k in (prune(c, removed) for c in node["children"]) if k is not None]
    if had_content and not out.get("components") and not out.get("children"):
        return None
    return out


def swap_material(doc: dict[str, Any], name: str, new_key: str) -> dict[str, Any]:
    """Replace the Blender material NAME by the Component new_key defined elsewhere."""
    pattern = re.compile(rf"^mat_material_{re.escape(name)}_[0-9a-f]{{8}}$")
    everything: list[dict[str, Any]] = list(doc.get("components", []))
    for child in doc.get("children", []):
        collect_components(child, everything)
    materials = sorted({c["key"] for c in everything if pattern.match(c.get("key", ""))})
    if len(materials) != 1:
        found = sorted(c["key"] for c in everything if c.get("key", "").startswith("mat_material_"))
        raise SystemExit(f"material {name!r} must match exactly one Component; matched {materials}; materials found: {found}")
    old_key = materials[0]

    doc = retarget(doc, old_key, new_key)
    by_key = {c["key"]: c for c in everything if c.get("key")}
    removed = {old_key}
    # Drop what only the removed material used (texture providers), repeating until stable.
    while True:
        used_by_removed: set[str] = set()
        used_by_kept: set[str] = set()
        for key, comp in by_key.items():
            referenced_components(comp, used_by_removed if key in removed else used_by_kept)
        grown = {k for k in used_by_removed - used_by_kept if k in by_key} - removed
        if not grown:
            break
        removed |= grown

    kept_assets: set[str] = set()
    dropped_assets: set[str] = set()
    for key, comp in by_key.items():
        referenced_assets(comp, dropped_assets if key in removed else kept_assets)
    doc["assets"] = {k: v for k, v in doc.get("assets", {}).items() if k not in dropped_assets or k in kept_assets}
    doc["components"] = [c for c in doc.get("components", []) if c.get("key") not in removed]
    doc["children"] = [k for k in (prune(c, removed) for c in doc.get("children", [])) if k is not None]
    return doc


def relativize_report(report_path: Path, root: Path) -> str:
    """Return report.json with absolute paths made relative to root; exit if one is outside root."""
    text = report_path.read_text(encoding="utf-8")
    outside: list[str] = []

    def fix(value: Any) -> Any:
        if isinstance(value, dict):
            return {k: fix(v) for k, v in value.items()}
        if isinstance(value, list):
            return [fix(v) for v in value]
        if isinstance(value, str) and value.startswith("/"):
            path = os.path.normpath(value)
            try:
                return Path(path).relative_to(root).as_posix()
            except ValueError:
                outside.append(value)
        return value

    fixed = fix(json.loads(text))
    if outside:
        raise SystemExit(f"report.json has absolute paths outside the repository root {root}: {outside}")
    return json.dumps(fixed, separators=(",", ":"), ensure_ascii=False) + ("\n" if text.endswith("\n") else "")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bundle_dir", type=Path)
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--prototype", action="store_true")
    parser.add_argument("--material", action="append", default=[], metavar="NAME=KEY")
    parser.add_argument("--relative-report", action="store_true")
    parser.add_argument("--name-key", action="append", metavar="REGEX")
    args = parser.parse_args()

    source = args.bundle_dir / "model.apply.json"
    doc = json.loads(source.read_text(encoding="utf-8"))
    content_root = find_content_root(args.bundle_dir)
    source_dir = args.bundle_dir.resolve().relative_to(content_root).as_posix()
    for spec in args.material:
        name, sep, key = spec.partition("=")
        if not sep or not name or not key:
            raise SystemExit(f"--material expects NAME=KEY, got {spec!r}")
        doc = swap_material(doc, name, key)
    name_key = None
    if args.name_key is not None:
        if len(args.name_key) > 1:
            raise SystemExit("--name-key may be given only once; join the patterns with |")
        try:
            name_key = re.compile(args.name_key[0])
        except re.error as e:
            raise SystemExit(f"--name-key is not a valid regular expression: {e}") from e
    report_text = None
    if args.relative_report:
        report_text = relativize_report(args.bundle_dir / "report.json", content_root.parent)
    fragment = build(doc, args.prefix, args.prototype, source_dir, name_key)
    target = args.bundle_dir / "fragment.json"
    target.write_text(json.dumps(fragment, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if report_text is not None:
        (args.bundle_dir / "report.json").write_text(report_text, encoding="utf-8")
    print(f"wrote {target}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
