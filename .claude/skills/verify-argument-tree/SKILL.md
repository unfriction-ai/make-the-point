---
name: verify-argument-tree
description: >-
  Formally check the ArgumentTree structural contract shared by
  validate-tree.py, argument-tree.schema.json, and render-pyramid.py: every
  tree the validator accepts must pass render-pyramid --check, and invalid
  shapes the schema or validator reject must stay rejected under generated
  trees inside the stated bounds. Use after any change to those three files,
  the ArgumentTree node shape in SKILL.md or pyramid.md, or this skill's
  checker. Not for model flagging judgment (use verify-make-the-point).
---

# Verify ArgumentTree contract

**Property.** Every ArgumentTree `validate-tree.py` accepts, `render-pyramid.py --check` accepts too (governing-thought heading, every claim, support line, evidenceGap flag, and note). Invalid shapes the schema or the validator reject stay rejected for generated trees inside the bounds below.

**Harm if broken.** A user (or eval) can get a tree that validates yet a diagram that drops claims, flags, or Caveats — or a broken tree that slips through.

**Tool.** Stdlib-only generated inputs over the real product modules and `argument-tree.schema.json`. No Hypothesis, no TLA+, no extra install. Python has no in-tree verifier for this invariant; exhaustive generation inside a small bound is the cheap check that still runs the real code.

## When to run

Run when a change touches any coverage path below, or when unsure whether a structural edit kept the contract. If those product files changed after the sync commit and this check was not re-run, treat the verification as stale and run it before trusting a pass. Move the sync commit forward only after this check passes and you confirm the checker still describes those files at the new commit.

## One command

From the repository root:

```bash
python3 .claude/skills/verify-argument-tree/scripts/check_contract.py
```

Exit 0 prints `OK   validate ⇒ --check; invalid shapes stay rejected`. Exit 1 prints `FINDING` lines. Needs only `python3`.

## Bounds

Recorded in `scripts/check_contract.py` as `BOUNDS` and printed on every run:

| Knob | Range |
| --- | --- |
| keyLine width | 1–3 |
| tree depth below keyLine | 0–2 |
| children per internal node | 1–2 |
| support lines per leaf | 0–2 (0 forces evidenceGap) |
| notes | 0–2 |
| roles / modes / logics / source kinds | full enums on a 1-leaf shape |

Invalid families mutated from each valid tree: gap-on-parent, leaf-no-evidence, blank-gap, empty-support, governing-mismatch, duplicate-id, bad-role, empty-keyline. Schema is not required to reject governing-mismatch or duplicate-id (the schema file has no equality or uniqueness constraint); the validator must.

A pass covers these bounds and families, not every possible JSON document.

## Coverage

| Path | What the check uses |
| --- | --- |
| `skills/make-the-point/scripts/validate-tree.py` | `validate_tree` |
| `skills/make-the-point/scripts/render-pyramid.py` | `render_markdown`, `check_markdown` |
| `skills/make-the-point/argument-tree.schema.json` | loaded; subset evaluator in `check_contract.py` for the constructs this schema uses |

Sync commit (last confirmed): `21024d973b5d90260aacbd8e844fb1072ce830b9`

## Finding vs modeling error

- **Finding.** `FINDING validate accepted … but --check failed` or `FINDING … accepted invalid shape …` — product or schema bug. Report it; do not weaken the property or change product code unless asked.
- **Modeling error.** `generator produced invalid tree` — the checker's valid grammar drifted. Fix `check_contract.py`, not the product.
- Schema evaluator supports only the constructs this schema uses (`type`, `const`, `enum`, `required`, `additionalProperties`, `properties`, `minItems`, `items`, `minLength`, `pattern`, `anyOf`, `not`, `$ref` into `$defs`). A new schema keyword needs an evaluator update before schema results count.

## Out of scope

- Whether analyze/construct flags the right claims (see `verify-make-the-point`).
- MECE / same-kind sibling judgment.
- Prose deriving only from the tree.
- Trees larger than the bounds.

After intentional contract changes, update the generator or invalid families here, re-run the command, then move the sync commit. Use `/maintain-formal-verification-skill` when the covered code changed without a recheck.
