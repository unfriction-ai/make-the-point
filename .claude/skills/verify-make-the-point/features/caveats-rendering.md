# Caveats rendering

The reply's diagram is the renderer's output for the reply's own tree. Flag lines sit inside their claim's bullet after its support, and the tree's notes follow as a **Caveats** list, so what the reader sees matches what the JSON says.

## Sub-features

- `render-match` makes the text before the `json` fence equal `render-pyramid.py` output for that fence.
- `render-flags` puts each `⚠` line in the claim's bullet after any `↳` support lines, with the right label. Unsupported claims have no `↳` line, so the flag follows the claim itself.
- `render-caveats` ends the diagram with `**Caveats**` and one bullet per note, exactly when the tree has notes.

## How to get to it (user POV)

- Run `/make-the-point <source>` in Claude Code and read the reply.
- Run `/make-the-point --debug <source>` to read the diagram above its JSON.

## Driving it with run.py

Preconditions:

- `run.py --doctor --ref <ref>` prints `doctor <ref>: OK`.
- Any shipped case works. `mixed-memo` exercises both flag labels.

- **Run a case.** Run `.claude/skills/verify-make-the-point/scripts/run.py --ref <ref> --cases mixed-memo`. The run line prints `valid=True`.
- **Match.** The summary row shows `diagram_ok` `1/1`.
- **Inspect a mismatch.** When `diagram_ok` is `0`, save the fence as `tree.json` and render it with the same ref's archived `skills/make-the-point/scripts/render-pyramid.py` (the plugin copy under `/tmp/notes-ws/<stamp>/` while the run is alive, or re-archive that ref). Diff that stdout against the reply text above the fence.
- **Structure.** On a tree that already matches, `python3 <that-copy>/skills/make-the-point/scripts/render-pyramid.py tree.json --check` prints `OK   <tree path>`. `--check` re-renders and checks that string; it does not compare the reply.

## Gotchas

- A reply that opens with a status line before `> ### ` fails `diagram_ok` even when the tree is right. That is a real contract failure, since SKILL.md forbids it.
- `diagram_ok` compares both sides with `str.strip()`, so leading or trailing whitespace alone does not fail it.
- Without `--debug` there is no fence to compare against. The harness always sends `--debug`.
- Diffing the checkout's `render-pyramid.py` against a reply scored from another ref measures the wrong file whenever those trees differ.
