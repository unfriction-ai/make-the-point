#!/usr/bin/env python3
"""Build data/corpus.jsonl from the arXiv listing (downloaded when no saved copy exists) plus API abstracts, and mark scope.

Usage: corpus.py <showcase dir>
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

UA = "research-script/1.0"
ATOM = "{http://www.w3.org/2005/Atom}"
BATCH = 100

SCOPE = re.compile(
    r"\b(llms?|large language models?|language models?|slms?|foundation models?|gpt[-\w.]*|chatgpt|claude|gemini|copilot|codex|"
    r"agents?|agentic|multi-agent|generative ai|genai|gen-ai|ai|a\.i\.|artificial intelligence|"
    r"prompts?|prompting|vibe[- ]coding|neural|deep learning|machine learning|ml|transformers?|"
    r"retrieval-augmented|rag|mcp|model context protocol|fine-tun\w+|code generation)\b",
    re.I,
)


def parse_listing(text: str) -> list[dict]:
    entries = []
    for block in text.split("<dt>")[1:]:
        arxiv_id = re.search(r'href ="/abs/([\d.]+)"', block).group(1)
        title = re.search(r"Title:</span>\s*(.*?)\s*</div>", block, re.S).group(1)
        subjects = re.findall(r"\(([a-z\-]+\.[A-Za-z\-]+)\)", re.search(r"list-subjects.*?</div>", block, re.S).group(0))
        entries.append({
            "id": arxiv_id,
            "title": " ".join(html.unescape(re.sub(r"<[^>]+>", "", title)).split()),
            "primary": subjects[0],
            "categories": subjects,
        })
    return entries


def fetch_abstracts(ids: list[str], cache: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for start in range(0, len(ids), BATCH):
        chunk = ids[start:start + BATCH]
        path = cache / f"api-{start:04d}.xml"
        if not path.exists():
            url = f"https://export.arxiv.org/api/query?id_list={','.join(chunk)}&max_results={BATCH}"
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as resp:
                path.write_bytes(resp.read())
            time.sleep(3)
        for entry in ET.parse(path).getroot().iter(f"{ATOM}entry"):
            arxiv_id = re.sub(r"v\d+$", "", entry.find(f"{ATOM}id").text.rsplit("/", 1)[-1])
            out[arxiv_id] = " ".join(entry.find(f"{ATOM}summary").text.split())
    return out


LISTING = "https://arxiv.org/list/cs.SE/2026-11?skip=0&show=2000"


def main(root: Path) -> int:
    listing = root / "data/raw/listing.html"
    if not listing.exists():
        listing.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(LISTING, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as resp:
            listing.write_bytes(resp.read())
    entries = parse_listing((root / "data/raw/listing.html").read_text(encoding="utf-8"))
    abstracts = fetch_abstracts([e["id"] for e in entries], root / "data/raw")
    missing = [e["id"] for e in entries if e["id"] not in abstracts]
    with (root / "data/corpus.jsonl").open("w", encoding="utf-8") as fh:
        for e in entries:
            e["abstract"] = abstracts.get(e["id"], "")
            title_hits = sorted({m.lower() for m in SCOPE.findall(e["title"])})
            abstract_hits = sorted({m.lower() for m in SCOPE.findall(e["abstract"])})
            e["scope_title_hits"] = title_hits
            e["scope_abstract_hits"] = abstract_hits
            e["in_scope"] = bool(title_hits) or len(abstract_hits) >= 2
            fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    n_in = sum(e["in_scope"] for e in entries)
    print(f"entries={len(entries)} abstracts_missing={len(missing)} in_scope={n_in} out_of_scope={len(entries) - n_in}")
    print(f"in_scope_by_title={sum(bool(e['scope_title_hits']) for e in entries)}")
    if missing:
        print("missing:", missing[:20])
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
