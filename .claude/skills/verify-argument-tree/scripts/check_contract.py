#!/usr/bin/env python3
"""Formal check of the ArgumentTree structural contract.

Property (users): every tree validate-tree.py accepts, render-pyramid.py --check
accepts too (heading, every claim/support/evidenceGap flag/note). Invalid shapes
the schema or the validator reject stay rejected under generated trees inside
the stated bounds.

Uses the real product modules and argument-tree.schema.json. Stdlib only.

Usage (from repository root):
  python3 .claude/skills/verify-argument-tree/scripts/check_contract.py
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import re
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any, Callable

REPO = Path(__file__).resolve().parents[4]
SKILL = REPO / "skills" / "make-the-point"
SCHEMA_PATH = SKILL / "argument-tree.schema.json"
VALIDATE_PATH = SKILL / "scripts" / "validate-tree.py"
RENDER_PATH = SKILL / "scripts" / "render-pyramid.py"

# Bounds: every combination of shape knobs below is explored (valid grammar),
# then each invalid family is applied to every valid tree. Keep small enough
# that one run stays under a few seconds on a laptop.
BOUNDS = {
    "key_line": (1, 3),
    "depth": (0, 2),
    "branching": (1, 2),
    "support_lines": (0, 2),
    "notes": (0, 2),
    "roles": ("reason", "evidence", "example", "rebuttal"),
    "modes": ("analyze", "construct"),
    "logics": ("inductive", "deductive"),
    "kinds": ("text", "link", "image"),
}


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


validate_mod = load_module(VALIDATE_PATH, "mtp_validate_tree")
render_mod = load_module(RENDER_PATH, "mtp_render_pyramid")
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


# --- Draft 2020-12 subset evaluator for this schema file ---------------------


def schema_errors(instance: Any, schema: dict[str, Any] | bool = SCHEMA, path: str = "$") -> list[str]:
    """Return errors if instance fails schema. Supports the constructs this file uses."""
    if schema is True:
        return []
    if schema is False:
        return [f"{path}: rejected by false schema"]
    errors: list[str] = []

    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/$defs/"):
            return [f"{path}: unsupported $ref {ref}"]
        name = ref.split("/")[-1]
        return schema_errors(instance, SCHEMA["$defs"][name], path)

    if "type" in schema:
        want = schema["type"]
        ok = {
            "object": isinstance(instance, dict),
            "array": isinstance(instance, list),
            "string": isinstance(instance, str),
            "integer": isinstance(instance, int) and not isinstance(instance, bool),
            "number": isinstance(instance, (int, float)) and not isinstance(instance, bool),
            "boolean": isinstance(instance, bool),
            "null": instance is None,
        }.get(want, False)
        if not ok:
            errors.append(f"{path}: type want {want}, got {type(instance).__name__}")
            return errors

    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: const want {schema['const']!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: enum want one of {schema['enum']}")

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: minLength {schema['minLength']}")
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            errors.append(f"{path}: pattern {schema['pattern']!r}")

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: minItems {schema['minItems']}")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for i, item in enumerate(instance):
                errors.extend(schema_errors(item, item_schema, f"{path}[{i}]"))

    if isinstance(instance, dict):
        required = schema.get("required") or []
        for key in required:
            if key not in instance:
                errors.append(f"{path}: missing required {key!r}")
        props = schema.get("properties") or {}
        additional = schema.get("additionalProperties", True)
        for key, value in instance.items():
            if key in props:
                errors.extend(schema_errors(value, props[key], f"{path}.{key}"))
            elif additional is False:
                errors.append(f"{path}: unexpected property {key!r}")
            elif isinstance(additional, dict):
                errors.extend(schema_errors(value, additional, f"{path}.{key}"))

    if "anyOf" in schema:
        if not any(not schema_errors(instance, option, path) for option in schema["anyOf"]):
            errors.append(f"{path}: no anyOf branch matched")
    if "not" in schema and not schema_errors(instance, schema["not"], path):
        errors.append(f"{path}: matched a forbidden (not) schema")

    return errors


def schema_ok(tree: Any) -> bool:
    return not schema_errors(tree)


def validate_ok(tree: Any) -> bool:
    return not validate_mod.validate_tree(tree)


def check_ok(tree: Any) -> tuple[bool, list[str]]:
    diagram = render_mod.render_markdown(tree)
    errors = render_mod.check_markdown(tree, diagram)
    return not errors, errors


# --- Generators --------------------------------------------------------------

TEXTS = (
    "Ship the core path only.",
    "Cut secondary surfaces.",
    "Marta's Lisbon trial.",
    "41% night escalations.",
    "Cost is $2,050/mo.",
    "See *notes* and `ids`.",
    "A <tag> & emoji: smile.",
)


def text_at(i: int) -> str:
    return TEXTS[i % len(TEXTS)] + (f" [{i}]" if i >= len(TEXTS) else "")


class IdMint:
    def __init__(self) -> None:
        self.n = 0

    def next(self) -> str:
        self.n += 1
        return f"N{self.n}"


def leaf(mint: IdMint, role: str, support_n: int, with_gap: bool) -> dict[str, Any]:
    node: dict[str, Any] = {
        "id": mint.next(),
        "claim": text_at(mint.n),
        "role": role,
    }
    if support_n > 0:
        node["support"] = [text_at(mint.n * 10 + j) for j in range(support_n)]
    if with_gap or support_n == 0:
        # Leaves need support and/or evidenceGap. Zero support forces a gap.
        node["evidenceGap"] = text_at(mint.n * 100)
    return node


def subtree(
    mint: IdMint,
    depth_left: int,
    branching: int,
    support_n: int,
    role: str,
    gap_on_leaf: bool,
) -> dict[str, Any]:
    if depth_left <= 0:
        return leaf(mint, role, support_n, gap_on_leaf)
    node: dict[str, Any] = {
        "id": mint.next(),
        "claim": text_at(mint.n),
        "role": role,
        "children": [
            subtree(mint, depth_left - 1, branching, support_n, role, gap_on_leaf)
            for _ in range(branching)
        ],
    }
    return node


def make_valid(
    *,
    key_line: int,
    depth: int,
    branching: int,
    support_n: int,
    notes_n: int,
    role: str,
    mode: str,
    logic: str,
    kind: str,
    gap_on_leaf: bool,
) -> dict[str, Any]:
    mint = IdMint()
    answer = text_at(0)
    tree: dict[str, Any] = {
        "version": 1,
        "mode": mode,
        "source": {"kind": kind, "ref": "memo", "excerpt": "short"},
        "scqa": {
            "situation": "Capacity is fixed.",
            "complication": "Demand grew.",
            "question": "What do we cut?",
            "answer": answer,
        },
        "governingThought": answer,
        "horizontalLogic": logic,
        "keyLine": [
            subtree(mint, depth, branching, support_n, role, gap_on_leaf) for _ in range(key_line)
        ],
    }
    if notes_n:
        tree["notes"] = [text_at(200 + i) for i in range(notes_n)]
    return tree


def iter_valid() -> list[dict[str, Any]]:
    lo_k, hi_k = BOUNDS["key_line"]
    lo_d, hi_d = BOUNDS["depth"]
    lo_b, hi_b = BOUNDS["branching"]
    lo_s, hi_s = BOUNDS["support_lines"]
    lo_n, hi_n = BOUNDS["notes"]
    trees: list[dict[str, Any]] = []
    # Cover the shape knobs; pin enums to one value each pass then rotate a few.
    for key_line in range(lo_k, hi_k + 1):
        for depth in range(lo_d, hi_d + 1):
            for branching in range(lo_b, hi_b + 1):
                for support_n in range(lo_s, hi_s + 1):
                    for notes_n in range(lo_n, hi_n + 1):
                        for gap_on_leaf in (False, True):
                            if support_n == 0 and not gap_on_leaf:
                                # Invalid leaf; skip in the valid grammar.
                                continue
                            trees.append(
                                make_valid(
                                    key_line=key_line,
                                    depth=depth,
                                    branching=branching if depth > 0 else 1,
                                    support_n=support_n,
                                    notes_n=notes_n,
                                    role="reason",
                                    mode="analyze",
                                    logic="inductive",
                                    kind="text",
                                    gap_on_leaf=gap_on_leaf,
                                )
                            )
    # Enum coverage on a single small shape.
    for role in BOUNDS["roles"]:
        for mode in BOUNDS["modes"]:
            for logic in BOUNDS["logics"]:
                for kind in BOUNDS["kinds"]:
                    trees.append(
                        make_valid(
                            key_line=1,
                            depth=0,
                            branching=1,
                            support_n=1,
                            notes_n=0,
                            role=role,
                            mode=mode,
                            logic=logic,
                            kind=kind,
                            gap_on_leaf=False,
                        )
                    )
    return trees


def first_leaf(node: dict[str, Any]) -> dict[str, Any]:
    children = node.get("children")
    if children:
        return first_leaf(children[0])
    return node


def first_parent(node: dict[str, Any]) -> dict[str, Any] | None:
    children = node.get("children")
    if not children:
        return None
    if not children[0].get("children"):
        return node
    return first_parent(children[0])


InvalidFamily = Callable[[dict[str, Any]], dict[str, Any] | None]


def inv_gap_on_parent(tree: dict[str, Any]) -> dict[str, Any] | None:
    parent = first_parent(tree["keyLine"][0])
    if parent is None:
        return None
    out = deepcopy(tree)
    target = first_parent(out["keyLine"][0])
    assert target is not None
    target["evidenceGap"] = "parent gap"
    return out


def inv_leaf_no_evidence(tree: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(tree)
    leaf_node = first_leaf(out["keyLine"][0])
    leaf_node.pop("support", None)
    leaf_node.pop("evidenceGap", None)
    return out


def inv_blank_gap(tree: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(tree)
    leaf_node = first_leaf(out["keyLine"][0])
    leaf_node.pop("support", None)
    leaf_node["evidenceGap"] = " "
    return out


def inv_empty_support(tree: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(tree)
    leaf_node = first_leaf(out["keyLine"][0])
    leaf_node["support"] = []
    leaf_node.pop("evidenceGap", None)
    return out


def inv_governing_mismatch(tree: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(tree)
    out["governingThought"] = "Not the SCQA answer."
    return out


def inv_duplicate_id(tree: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(tree)
    root = out["keyLine"][0]
    if len(out["keyLine"]) >= 2:
        out["keyLine"][1]["id"] = root["id"]
        return out
    children = root.get("children")
    if children:
        children[0]["id"] = root["id"]
        return out
    # One lone leaf: add a second key-line node that reuses the id.
    sibling = deepcopy(root)
    sibling["claim"] = text_at(999)
    out["keyLine"].append(sibling)
    return out


def inv_bad_role(tree: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(tree)
    out["keyLine"][0]["role"] = "thesis"
    return out


def inv_empty_keyline(tree: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(tree)
    out["keyLine"] = []
    return out


INVALID_FAMILIES: list[tuple[str, InvalidFamily, set[str]]] = [
    # name, mutator, who must reject: "validate", "schema", or both
    ("gap-on-parent", inv_gap_on_parent, {"validate", "schema"}),
    ("leaf-no-evidence", inv_leaf_no_evidence, {"validate", "schema"}),
    ("blank-gap", inv_blank_gap, {"validate", "schema"}),
    ("empty-support", inv_empty_support, {"validate", "schema"}),
    ("governing-mismatch", inv_governing_mismatch, {"validate"}),
    ("duplicate-id", inv_duplicate_id, {"validate"}),
    ("bad-role", inv_bad_role, {"validate", "schema"}),
    ("empty-keyline", inv_empty_keyline, {"validate", "schema"}),
]


# --- Runner ------------------------------------------------------------------


def run(seed: int = 0) -> int:
    random.seed(seed)
    failures: list[str] = []
    valid_trees = iter_valid()
    accepted = 0
    checked = 0

    for i, tree in enumerate(valid_trees):
        v_err = validate_mod.validate_tree(tree)
        if v_err:
            # Generator bug, not a product finding: the grammar must only emit valid trees.
            failures.append(f"generator produced invalid tree #{i}: {v_err[:3]}")
            continue
        accepted += 1
        if not schema_ok(tree):
            failures.append(
                f"FINDING schema rejects a validate-accepted tree #{i}: {schema_errors(tree)[:3]}"
            )
            continue
        ok, c_err = check_ok(tree)
        checked += 1
        if not ok:
            failures.append(
                f"FINDING validate accepted tree #{i} but --check failed: {c_err[:5]}"
            )

    invalid_cases = 0
    for tree in valid_trees:
        if validate_mod.validate_tree(tree):
            continue
        for name, mutator, must in INVALID_FAMILIES:
            broken = mutator(tree)
            if broken is None:
                continue
            invalid_cases += 1
            v_rejects = not validate_ok(broken)
            s_rejects = not schema_ok(broken)
            if "validate" in must and not v_rejects:
                failures.append(f"FINDING validate accepted invalid shape {name}")
            if "schema" in must and not s_rejects:
                failures.append(f"FINDING schema accepted invalid shape {name}")

    print(f"bounds: {BOUNDS}")
    print(f"valid trees generated: {len(valid_trees)}")
    print(f"validate-accepted: {accepted}")
    print(f"--check exercised: {checked}")
    print(f"invalid mutations checked: {invalid_cases}")
    if failures:
        # Deduplicate while keeping order.
        seen: set[str] = set()
        uniq: list[str] = []
        for item in failures:
            if item not in seen:
                seen.add(item)
                uniq.append(item)
        print(f"FAIL {len(uniq)} finding(s)")
        for item in uniq[:40]:
            print(f"  - {item}")
        if len(uniq) > 40:
            print(f"  ... {len(uniq) - 40} more")
        return 1
    print("OK   validate ⇒ --check; invalid shapes stay rejected")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    if not SCHEMA_PATH.is_file() or not VALIDATE_PATH.is_file() or not RENDER_PATH.is_file():
        print("FAIL missing product files under skills/make-the-point/", file=sys.stderr)
        return 2
    return run(seed=args.seed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
