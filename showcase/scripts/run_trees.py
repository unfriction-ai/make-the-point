#!/usr/bin/env python3
"""Run /make-the-point headless on each picked paper and keep the validated ArgumentTree.

Usage: run_trees.py <showcase dir> [--ids id,id] [--model sonnet] [--parallel 4] [--attempts 2]
Per paper: trees/<id>.json (the tree), trees/<id>.reply.md (raw reply), one row in trees/ledger.jsonl.
A paper with a valid tree in the ledger is not run again.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

WORK = Path("/tmp/mtp-papers")
FENCE = re.compile(r"```json\s*\n(.*?)\n```", re.S)
LOCK = threading.Lock()
OUT = "trees"
INLINE = False


def build_plugin(repo: Path) -> Path:
    plugin = WORK / f"plugin-{OUT}"
    shutil.rmtree(plugin, ignore_errors=True)
    plugin.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", "HEAD"], cwd=repo, capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(plugin)], input=archive.stdout, check=True)
    shutil.rmtree(plugin / ".claude", ignore_errors=True)
    return plugin


def drive(root: Path, plugin: Path, validator: Path, paper_id: str, model: str, attempt: int) -> dict:
    desk = WORK / f"desk-{OUT}" / f"{paper_id}-{attempt}"
    shutil.rmtree(desk, ignore_errors=True)
    desk.mkdir(parents=True)
    text = (root / "data/papers" / paper_id / "paper.txt").read_text(encoding="utf-8").replace("\x00", "")
    if not INLINE:
        (desk / "paper.txt").write_text(text, encoding="utf-8")
    source = text if INLINE else "paper.txt"
    scripts = plugin / "skills/make-the-point/scripts"
    cmd = [
        "claude", "-p", f"/make-the-point:make-the-point --debug {source}",
        "--plugin-dir", str(plugin), "--setting-sources", "", "--strict-mcp-config",
        "--no-session-persistence", "--model", model, "--add-dir", str(plugin),
        "--output-format", "json",
        "--allowedTools", "Read", "Write", "Bash(mktemp:*)",
        f"Bash(python3 {scripts}/validate-tree.py:*)", f"Bash(python3 {scripts}/render-pyramid.py:*)",
    ]
    row = {"id": paper_id, "attempt": attempt, "model": model, "valid": False, "inline": INLINE}
    started = time.time()
    try:
        proc = subprocess.run(cmd, cwd=desk, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        row.update(reason="timeout after 900s", seconds=round(time.time() - started))
        return row
    row["seconds"] = round(time.time() - started)
    row["exit"] = proc.returncode
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        row["reason"] = f"no JSON from claude: {(proc.stdout or proc.stderr)[:300]}"
        return row
    usage = out.get("usage", {})
    row.update(
        cost_usd=out.get("total_cost_usd"), turns=out.get("num_turns"),
        input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
        cache_read=usage.get("cache_read_input_tokens"), cache_write=usage.get("cache_creation_input_tokens"),
    )
    reply = out.get("result") or ""
    (root / OUT / f"{paper_id}.reply.md").write_text(reply, encoding="utf-8")
    if out.get("is_error"):
        row["reason"] = f"claude error: {reply[:300]}"
        return row
    fences = FENCE.findall(reply)
    if not fences:
        row["reason"] = "reply has no json fence"
        return row
    tree_path = root / OUT / f"{paper_id}.json"
    candidate = desk / "tree.json"
    candidate.write_text(fences[-1], encoding="utf-8")
    check = subprocess.run([sys.executable, str(validator), str(candidate)], capture_output=True, text=True)
    if check.returncode != 0:
        row["reason"] = f"validate-tree exit {check.returncode}: {(check.stdout + check.stderr).strip()[:300]}"
        return row
    shutil.copy(candidate, tree_path)
    row["valid"] = True
    row["diagram_first"] = reply.lstrip().startswith("> ### ")
    return row


def run_paper(root, plugin, validator, paper_id, model, attempts) -> dict:
    row = {}
    for attempt in range(1, attempts + 1):
        try:
            row = drive(root, plugin, validator, paper_id, model, attempt)
        except Exception as exc:
            row = {"id": paper_id, "attempt": attempt, "model": model, "valid": False, "inline": INLINE, "reason": f"driver error: {exc}"}
        with LOCK:
            with (root / OUT / "ledger.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"  {paper_id} #{attempt}: valid={row['valid']} {row.get('seconds')}s ${row.get('cost_usd')} {row.get('reason', '')}", flush=True)
        if row["valid"]:
            break
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--ids")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--attempts", type=int, default=2)
    ap.add_argument("--inline", action="store_true", help="pass the paper text in the prompt, so a long paper is not read as a file in pieces")
    ap.add_argument("--out", default="trees", help="folder under the showcase dir for trees and the ledger")
    args = ap.parse_args()
    global OUT, INLINE
    OUT = args.out
    INLINE = args.inline
    root = args.root.resolve()
    repo = root.parent
    ids = args.ids.split(",") if args.ids else json.loads((root / "data/sample.json").read_text())
    (root / OUT).mkdir(exist_ok=True)
    ledger = root / OUT / "ledger.jsonl"
    done = set()
    if ledger.exists():
        done = {r["id"] for r in map(json.loads, ledger.open(encoding="utf-8")) if r["valid"] and (r.get("inline") or not INLINE)}
    todo = [i for i in ids if i not in done and (root / "data/papers" / i / "paper.txt").exists()]
    print(f"picked={len(ids)} already_valid={len(done & set(ids))} to_run={len(todo)}")
    if not todo:
        return 0
    plugin = build_plugin(repo)
    validator = repo / "skills/make-the-point/scripts/validate-tree.py"
    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        rows = list(pool.map(lambda i: run_paper(root, plugin, validator, i, args.model, args.attempts), todo))
    print(f"ran={len(rows)} valid={sum(r['valid'] for r in rows)} cost=${sum(r.get('cost_usd') or 0 for r in rows):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
