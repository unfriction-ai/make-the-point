#!/usr/bin/env python3
"""Pick papers, download each PDF into its own folder, and extract text with pdftotext.

Usage: fetch_text.py <showcase dir> --sample N [--seed S] | --all
Writes data/sample.json (ordered ids) and data/papers/<id>/paper.{pdf,txt}; logs failures to data/fetch-skips.jsonl.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

UA = "research-script/1.0"
MAX_CHARS = 150_000
REFS = re.compile(r"^\s*(\d+\.?\s+)?(references|bibliography)\s*$", re.I | re.M)


def body_text(raw: str) -> tuple[str, dict]:
    info = {"raw_chars": len(raw), "refs_cut": False, "truncated": False}
    hits = [m for m in REFS.finditer(raw) if m.start() > len(raw) * 0.4]
    if hits:
        end = hits[0].start()
        tail = raw[end:]
        appendix = re.search(r"^\s*(appendix|[A-Z]\s+appendix|appendices)\b.*$", tail, re.I | re.M)
        raw = raw[:end] + (tail[appendix.start():] if appendix else "")
        info["refs_cut"] = True
    if len(raw) > MAX_CHARS:
        raw = raw[:MAX_CHARS]
        info["truncated"] = True
    info["chars"] = len(raw)
    return raw, info


def fetch(root: Path, paper: dict) -> dict:
    folder = root / "data/papers" / paper["id"]
    folder.mkdir(parents=True, exist_ok=True)
    pdf, txt, meta = folder / "paper.pdf", folder / "paper.txt", folder / "meta.json"
    if txt.exists() and meta.exists():
        return json.loads(meta.read_text())
    if not pdf.exists():
        req = urllib.request.Request(f"https://arxiv.org/pdf/{paper['id']}", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = resp.read()
        time.sleep(3)
        if not data.startswith(b"%PDF"):
            raise RuntimeError("download is not a PDF")
        pdf.write_bytes(data)
    proc = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"pdftotext exit {proc.returncode}: {proc.stderr.decode(errors='replace')[:200]}")
    text, info = body_text(proc.stdout.decode("utf-8", errors="replace"))
    if info["chars"] < 5000:
        raise RuntimeError(f"extracted text too short ({info['chars']} chars)")
    header = f"Title: {paper['title']}\narXiv: {paper['id']}\n\n"
    txt.write_text(header + text, encoding="utf-8")
    info.update(id=paper["id"], pdf_bytes=pdf.stat().st_size)
    meta.write_text(json.dumps(info))
    return info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--sample", type=int)
    ap.add_argument("--seed", type=int, default=2611)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    if not args.all and not args.sample:
        ap.error("pass --sample N or --all")
    corpus = [json.loads(line) for line in (args.root / "data/corpus.jsonl").open(encoding="utf-8")]
    scope = sorted((p for p in corpus if p["in_scope"]), key=lambda p: p["id"])
    picked = scope if args.all else random.Random(args.seed).sample(scope, args.sample)
    picked.sort(key=lambda p: p["id"])
    (args.root / "data/sample.json").write_text(json.dumps([p["id"] for p in picked], indent=1))
    ok, skips = 0, []
    for paper in picked:
        try:
            fetch(args.root, paper)
            ok += 1
        except Exception as exc:
            skips.append({"id": paper["id"], "stage": "fetch", "reason": str(exc)})
            print(f"skip {paper['id']}: {exc}", flush=True)
    (args.root / "data/fetch-skips.jsonl").write_text("".join(json.dumps(s) + "\n" for s in skips))
    print(f"picked={len(picked)} fetched={ok} skipped={len(skips)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
