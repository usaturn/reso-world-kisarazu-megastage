"""Turn a bundle's model.apply.json into a fragment that content/main.json can include.

Usage:
    uv run --no-project python scripts/bundle_fragment.py <bundle_dir> --prefix <p> [--prototype]
        [--material NAME=KEY ...] [--relative-report] [--name-key REGEX]
        [--part-key REGEX] [--rotation-param NAME=PARAM ...] [--unmanaged-rotation NAME ...]
        [--unmanaged-position NAME ...] [--children-param NAME=PARAM ...]
        [--root-unmanaged position|rotation ...] [--root-component KEY=TYPE ...]
        [--root-field KEY.MEMBER=JSON ...]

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

--part-key REGEX (at most one) names the parts of a hierarchy (an export with
--preserve-hierarchy). Every Slot whose name fully matches REGEX gets a key made
from its name instead of the exported key: "${key}-<name>" inside the prototype
(with --prototype) and "<p>-<name>" elsewhere, so the key survives a new export
and the prototype can still be placed many times. The "$slot:" and
"$slot-member:" references follow; Component and asset keys are unchanged. The
script exits non-zero and writes nothing when REGEX is invalid, matches no Slot,
matches two Slots with the same name, matches a Slot that --name-key also
matches, or a new key equals another key of the fragment.

--rotation-param NAME=PARAM (repeatable, needs --prototype) makes the rotation
of the Slot named NAME a parameter of the prototype: its "rotation" becomes
"${PARAM}", so every "$prototype" row passes PARAM in "$with" (a quaternion
[x, y, z, w]; [0, 0, 0, 1] keeps the exported pose when the export has no
rotation). The Slot must be inside the prototype and the only Slot with that
name; PARAM is ASCII letters, digits, "-" and "_" and is not key, name, position
or rotation. Otherwise the script exits non-zero and writes nothing.

--unmanaged-rotation NAME (repeatable) takes the rotation of the Slot named NAME
out of the transforms that apply converges: the Slot gets "managedFields" with
its other declared transforms ("position" and "scale"), so a native driver or
ProtoFlux can drive its Rotation without the next apply writing the declared
value back. The declared rotation (a literal or a --rotation-param parameter)
stays in the fragment. The Slot must be the only Slot with that name in the
fragment and must declare position or scale; otherwise the script exits
non-zero and writes nothing.

--unmanaged-position NAME (repeatable) does the same for the position of the
Slot named NAME: "managedFields" lists its other declared transforms
("rotation" and "scale"), and the declared position stays in the fragment.
Given together with --unmanaged-rotation for one Slot, both are taken out and
"managedFields" keeps only "scale". The same rules apply: a name repeated within
one option, a name that does not match exactly one Slot, or a Slot left with no
managed transform makes the script exit non-zero and write nothing.

--children-param NAME=PARAM (repeatable, needs --prototype) lets every
"$prototype" row give the Slot named NAME its children: the Slot's "children"
becomes "${PARAM}", so each row passes PARAM in "$with" (an array of nodes,
which may hold "$prototype" rows; [] for none). The Slot must be inside the
prototype, the only Slot with that name, and have no exported children; PARAM
follows the --rotation-param rules and differs from the --rotation-param
parameters. Otherwise the script exits non-zero and writes nothing.

--root-unmanaged FIELD (repeatable, needs --prototype; FIELD is position or
rotation) takes that transform of the prototype root (the Slot named "${name}"
that every "$prototype" row places, which the --unmanaged-* options cannot
select by name) out of the transforms that apply converges, so the Slot can be
moved at runtime (grabbed or driven) without the next apply writing the
declared value back. The root gets "managedFields" with the transforms of
position, rotation and scale that are not given; with both FIELDs only "scale"
stays. The declared "${position}" and "${rotation}" stay in the prototype. A
FIELD given twice makes the script exit non-zero and write nothing.

--root-component KEY=TYPE (repeatable, needs --prototype) adds a Component of
the type TYPE to the prototype root, after its ObjectRoot and the exported root
Components, in the order given. Its key is "${key}-KEY", so every "$prototype"
row gets its own. --root-field KEY.MEMBER=JSON (repeatable) puts the JSON value
(such as true, "NoCollision" or [0.4, 1.6, 0.4]) in the "fields" of that
Component under MEMBER; the value is written as given, and no prefix is added
to the references in it. KEY follows the --rotation-param PARAM rules. A KEY
given twice, a "${key}-KEY" that is already a key of the prototype, a
--root-field whose KEY no --root-component gives, a MEMBER given twice for one
KEY, or a value that is not JSON makes the script exit non-zero and write
nothing. The script does not check TYPE, MEMBER or the value against Resonite;
look them up with Reflection and validate the result.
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
PARAM = re.compile(r"^[A-Za-z0-9_-]+$")
PROTOTYPE_PARAMS = {"key", "name", "position", "rotation"}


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


def find_slots(nodes: list[dict[str, Any]], name: str, out: list[dict[str, Any]]) -> None:
    """Collect the slot objects named name in the trees."""
    for node in nodes:
        slot = node.get("slot", {})
        if slot.get("name") == name:
            out.append(slot)
        find_slots(node.get("children", []), name, out)


def part_keys(
    children: list[dict[str, Any]],
    part_key: re.Pattern[str],
    inst_keys: set[str],
    name_keys: set[str],
    key_map: dict[str, str],
    prefix: str,
) -> dict[str, str]:
    """Map the exported key of every Slot whose name matches part_key to a key made from its name."""
    slots: list[tuple[str, str]] = []
    for c in children:
        collect_slots(c, slots)
    matched = [(k, n) for k, n in slots if part_key.fullmatch(n)]
    if not matched:
        raise SystemExit(f"--part-key {part_key.pattern!r} matches no Slot name")
    names = [n for _, n in matched]
    duplicated = sorted({n for n in names if names.count(n) > 1})
    if duplicated:
        raise SystemExit(f"--part-key {part_key.pattern!r} matches several Slots with the same name: {duplicated}")
    both = sorted(n for k, n in matched if k in name_keys)
    if both:
        raise SystemExit(f"--part-key and --name-key both match these Slots: {both}")
    new = {k: (f"${{key}}-{n}" if k in inst_keys else f"{prefix}-{n}") for k, n in matched}
    others = {v for k, v in key_map.items() if k not in new}
    others |= {f"{prefix}-root", f"{prefix}-providers", prefix, "${key}", "${key}-root"}
    clash = sorted(set(new.values()) & others)
    if clash:
        raise SystemExit(f"--part-key keys collide with other keys: {clash}")
    return new


def set_rotation_params(
    template: dict[str, Any], shared: list[dict[str, Any]], rotation_params: list[tuple[str, str]]
) -> None:
    """Replace the rotation of each named Slot inside the prototype by a parameter."""
    names = [n for n, _ in rotation_params]
    params = [p for _, p in rotation_params]
    for label, values in (("Slot names", names), ("parameters", params)):
        repeated = sorted({v for v in values if values.count(v) > 1})
        if repeated:
            raise SystemExit(f"--rotation-param repeats {label}: {repeated}")
    for name, param in rotation_params:
        if not PARAM.match(param) or param in PROTOTYPE_PARAMS:
            raise SystemExit(
                f"--rotation-param {name}={param}: PARAM must use ASCII letters, digits, '-' or '_' "
                f"and must not be one of {sorted(PROTOTYPE_PARAMS)}"
            )
        outside: list[dict[str, Any]] = []
        find_slots(shared, name, outside)
        if outside:
            raise SystemExit(f"--rotation-param: the Slot {name!r} is outside the prototype")
        found: list[dict[str, Any]] = []
        find_slots(template.get("children", []), name, found)
        if len(found) != 1:
            raise SystemExit(f"--rotation-param: {len(found)} Slots in the prototype are named {name!r}; expected 1")
        found[0]["rotation"] = f"${{{param}}}"


def unmanage_transforms(trees: list[dict[str, Any]], rotations: list[str], positions: list[str]) -> None:
    """Keep the rotation and/or position of each named Slot out of the transforms that apply manages."""
    options = (("--unmanaged-rotation", "rotation", rotations), ("--unmanaged-position", "position", positions))
    for option, _, names in options:
        repeated = sorted({n for n in names if names.count(n) > 1})
        if repeated:
            raise SystemExit(f"{option} repeats Slot names: {repeated}")
    for name in dict.fromkeys([*rotations, *positions]):
        given = [(option, field) for option, field, names in options if name in names]
        label = " and ".join(option for option, _ in given)
        found: list[dict[str, Any]] = []
        find_slots(trees, name, found)
        if len(found) != 1:
            raise SystemExit(f"{label}: {len(found)} Slots are named {name!r}; expected 1")
        unmanaged = {field for _, field in given}
        managed = [f for f in ("position", "rotation", "scale") if f in found[0] and f not in unmanaged]
        if not managed:
            raise SystemExit(f"{label}: the Slot {name!r} keeps no declared transform to manage")
        found[0]["managedFields"] = managed


def find_nodes(nodes: list[dict[str, Any]], name: str, out: list[dict[str, Any]]) -> None:
    """Collect the nodes whose Slot is named name in the trees."""
    for node in nodes:
        if node.get("slot", {}).get("name") == name:
            out.append(node)
        find_nodes(node.get("children", []), name, out)


def set_children_params(
    template: dict[str, Any],
    shared: list[dict[str, Any]],
    children_params: list[tuple[str, str]],
    rotation_params: list[tuple[str, str]],
) -> None:
    """Replace the children of each named Slot inside the prototype by a parameter."""
    names = [n for n, _ in children_params]
    params = [p for _, p in children_params]
    for label, values in (("Slot names", names), ("parameters", params)):
        repeated = sorted({v for v in values if values.count(v) > 1})
        if repeated:
            raise SystemExit(f"--children-param repeats {label}: {repeated}")
    rotation_names = {p for _, p in rotation_params}
    for name, param in children_params:
        if not PARAM.match(param) or param in PROTOTYPE_PARAMS or param in rotation_names:
            raise SystemExit(
                f"--children-param {name}={param}: PARAM must use ASCII letters, digits, '-' or '_', "
                f"must not be one of {sorted(PROTOTYPE_PARAMS)} and must differ from the --rotation-param parameters"
            )
        outside: list[dict[str, Any]] = []
        find_nodes(shared, name, outside)
        if outside:
            raise SystemExit(f"--children-param: the Slot {name!r} is outside the prototype")
        found: list[dict[str, Any]] = []
        find_nodes(template.get("children", []), name, found)
        if len(found) != 1:
            raise SystemExit(f"--children-param: {len(found)} Slots in the prototype are named {name!r}; expected 1")
        if found[0].get("children"):
            raise SystemExit(f"--children-param: the Slot {name!r} already has exported children")
        found[0]["children"] = f"${{{param}}}"


def unmanage_root(template: dict[str, Any], fields: list[str]) -> None:
    """Keep the given transforms of the prototype root out of the transforms that apply manages."""
    repeated = sorted({f for f in fields if fields.count(f) > 1})
    if repeated:
        raise SystemExit(f"--root-unmanaged repeats fields: {repeated}")
    template["slot"]["managedFields"] = [f for f in ("position", "rotation", "scale") if f not in fields]


def parse_root_components(component_specs: list[str], field_specs: list[str]) -> list[dict[str, Any]]:
    """Turn --root-component KEY=TYPE and --root-field KEY.MEMBER=JSON into Components keyed "${key}-KEY"."""
    components: dict[str, dict[str, Any]] = {}
    for spec in component_specs:
        name, sep, type_name = spec.partition("=")
        if not sep or not name or not type_name:
            raise SystemExit(f"--root-component expects KEY=TYPE, got {spec!r}")
        if not PARAM.match(name):
            raise SystemExit(f"--root-component {spec}: KEY must use ASCII letters, digits, '-' or '_'")
        if name in components:
            raise SystemExit(f"--root-component repeats the key {name!r}")
        components[name] = {"key": f"${{key}}-{name}", "type": type_name}
    for spec in field_specs:
        target, sep, value = spec.partition("=")
        name, dot, member = target.partition(".")
        if not sep or not dot or not name or not member:
            raise SystemExit(f"--root-field expects KEY.MEMBER=JSON, got {spec!r}")
        if name not in components:
            raise SystemExit(f"--root-field {target}: no --root-component gives the key {name!r}")
        fields = components[name].setdefault("fields", {})
        if member in fields:
            raise SystemExit(f"--root-field repeats {target}")
        try:
            fields[member] = json.loads(value)
        except json.JSONDecodeError as e:
            raise SystemExit(f"--root-field {target}: the value is not JSON: {e}") from e
    return list(components.values())


def add_root_components(
    template: dict[str, Any], shared: list[dict[str, Any]], components: list[dict[str, Any]]
) -> None:
    """Append the Components to the prototype root; their keys must be new to the fragment."""
    taken: set[str] = set()
    walk_keys(template, taken)
    for c in shared:
        walk_keys(c, taken)
    clash = sorted(c["key"] for c in components if c["key"] in taken)
    if clash:
        raise SystemExit(f"--root-component keys collide with other keys: {clash}")
    template["components"].extend(components)


def build(
    doc: dict[str, Any],
    prefix: str,
    prototype: bool,
    source_dir: str,
    name_key: re.Pattern[str] | None = None,
    part_key: re.Pattern[str] | None = None,
    rotation_params: list[tuple[str, str]] | None = None,
    unmanaged_rotations: list[str] | None = None,
    children_params: list[tuple[str, str]] | None = None,
    unmanaged_positions: list[str] | None = None,
    root_unmanaged: list[str] | None = None,
    added_root_components: list[dict[str, Any]] | None = None,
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

    name_keys: set[str] = set()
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
        name_keys = matched_keys

    if part_key is not None:
        key_map.update(part_keys(children, part_key, inst_keys, name_keys, key_map, prefix))
    if rotation_params and not prototype:
        raise SystemExit("--rotation-param needs --prototype")
    if children_params and not prototype:
        raise SystemExit("--children-param needs --prototype")
    if root_unmanaged and not prototype:
        raise SystemExit("--root-unmanaged needs --prototype")
    if added_root_components and not prototype:
        raise SystemExit("--root-component needs --prototype")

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
        shared_children = [rename(c, key_map, asset_map) for c in shared]
        if rotation_params:
            set_rotation_params(template, shared_children, rotation_params)
        if unmanaged_rotations or unmanaged_positions:
            unmanage_transforms(
                [*template["children"], *shared_children], unmanaged_rotations or [], unmanaged_positions or []
            )
        if children_params:
            set_children_params(template, shared_children, children_params, rotation_params or [])
        if root_unmanaged:
            unmanage_root(template, root_unmanaged)
        if added_root_components:
            add_root_components(template, shared_children, added_root_components)
        fragment["prototypes"] = {prefix: template}
        fragment["children"] = [
            {"slot": {"key": f"{prefix}-providers", "name": f"{prefix}-providers"}, "children": shared_children}
        ]
    else:
        fragment["children"] = [
            {
                "slot": {"key": prefix, "name": prefix},
                "components": [object_root, *[rename(c, key_map, asset_map) for c in root_components]],
                "children": [rename(c, key_map, asset_map) for c in children],
            }
        ]
        if unmanaged_rotations or unmanaged_positions:
            unmanage_transforms(
                fragment["children"][0]["children"], unmanaged_rotations or [], unmanaged_positions or []
            )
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
    parser.add_argument("--part-key", action="append", metavar="REGEX")
    parser.add_argument("--rotation-param", action="append", default=[], metavar="NAME=PARAM")
    parser.add_argument("--unmanaged-rotation", action="append", default=[], metavar="NAME")
    parser.add_argument("--unmanaged-position", action="append", default=[], metavar="NAME")
    parser.add_argument("--children-param", action="append", default=[], metavar="NAME=PARAM")
    parser.add_argument("--root-unmanaged", action="append", default=[], choices=["position", "rotation"])
    parser.add_argument("--root-component", action="append", default=[], metavar="KEY=TYPE")
    parser.add_argument("--root-field", action="append", default=[], metavar="KEY.MEMBER=JSON")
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
    part_key = None
    if args.part_key is not None:
        if len(args.part_key) > 1:
            raise SystemExit("--part-key may be given only once; join the patterns with |")
        try:
            part_key = re.compile(args.part_key[0])
        except re.error as e:
            raise SystemExit(f"--part-key is not a valid regular expression: {e}") from e
    rotation_params: list[tuple[str, str]] = []
    for spec in args.rotation_param:
        name, sep, param = spec.partition("=")
        if not sep or not name or not param:
            raise SystemExit(f"--rotation-param expects NAME=PARAM, got {spec!r}")
        rotation_params.append((name, param))
    children_params: list[tuple[str, str]] = []
    for spec in args.children_param:
        name, sep, param = spec.partition("=")
        if not sep or not name or not param:
            raise SystemExit(f"--children-param expects NAME=PARAM, got {spec!r}")
        children_params.append((name, param))
    added_root_components = parse_root_components(args.root_component, args.root_field)
    report_text = None
    if args.relative_report:
        report_text = relativize_report(args.bundle_dir / "report.json", content_root.parent)
    fragment = build(
        doc,
        args.prefix,
        args.prototype,
        source_dir,
        name_key,
        part_key,
        rotation_params,
        args.unmanaged_rotation,
        children_params,
        args.unmanaged_position,
        args.root_unmanaged,
        added_root_components,
    )
    target = args.bundle_dir / "fragment.json"
    target.write_text(json.dumps(fragment, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if report_text is not None:
        (args.bundle_dir / "report.json").write_text(report_text, encoding="utf-8")
    print(f"wrote {target}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
