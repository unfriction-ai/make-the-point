#!/usr/bin/env python3
"""Derive every chart input from the validated trees. Nothing here calls a model.

Usage: metrics.py <showcase dir>
Writes data/papers.csv (one row per tree) and data/leaves.csv (one row per leaf).
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

WPM = 238
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def words(text: str) -> int:
    return len(text.split())


def walk(nodes, depth=1, key=None):
    for node in nodes:
        top = key or node["id"]
        yield node, depth, top
        yield from walk(node.get("children", []), depth + 1, top)


def status(node) -> str:
    if "evidenceGap" not in node:
        return "supported"
    return "weak" if node.get("support") else "unsupported"


def norm_numbers(text: str) -> set[str]:
    return {n.replace(",", "") for n in NUMBER.findall(text)}


def main(root: Path) -> int:
    corpus = {p["id"]: p for p in map(json.loads, (root / "data/corpus.jsonl").open(encoding="utf-8"))}
    papers, leaves = [], []
    for path in sorted((root / "trees").glob("*.json")):
        pid = path.stem
        tree = json.loads(path.read_text(encoding="utf-8"))
        paper_text = (root / "data/papers" / pid / "paper.txt").read_text(encoding="utf-8")
        paper_numbers = norm_numbers(paper_text)
        nodes = list(walk(tree["keyLine"]))
        tree_words = words(tree["governingThought"]) + sum(words(n) for n in tree.get("notes", []))
        counts = {"supported": 0, "weak": 0, "unsupported": 0}
        support_numbers = grounded = 0
        for node, depth, top in nodes:
            tree_words += words(node["claim"]) + sum(words(s) for s in node.get("support", [])) + words(node.get("evidenceGap", ""))
            if "children" in node:
                continue
            st = status(node)
            counts[st] += 1
            nums = set().union(*(norm_numbers(s) for s in node.get("support", []))) if node.get("support") else set()
            support_numbers += len(nums)
            grounded += len(nums & paper_numbers)
            leaves.append({
                "paper": pid, "leaf": node["id"], "key": top, "depth": depth, "role": node["role"], "status": st,
                "support_lines": len(node.get("support", [])), "support_numbers": len(nums),
                "support_numbers_in_paper": len(nums & paper_numbers), "gap": node.get("evidenceGap", ""),
            })
        n_leaves = sum(counts.values())
        paper_words = words(paper_text)
        capped = json.loads((root / "data/papers" / pid / "meta.json").read_text())["truncated"]
        papers.append({
            "paper": pid, "title": corpus[pid]["title"], "primary": corpus[pid]["primary"],
            "logic": tree["horizontalLogic"], "key_line": len(tree["keyLine"]), "nodes": len(nodes), "leaves": n_leaves,
            "depth": max(d for _, d, _ in nodes), "notes": len(tree.get("notes", [])),
            "supported": counts["supported"], "weak": counts["weak"], "unsupported": counts["unsupported"],
            "flagged_share": round((counts["weak"] + counts["unsupported"]) / n_leaves, 4),
            "paper_words": paper_words, "tree_words": tree_words, "thought_words": words(tree["governingThought"]),
            "paper_minutes": round(paper_words / WPM, 2), "tree_minutes": round(tree_words / WPM, 2),
            "compression": round(paper_words / tree_words, 2),
            "support_numbers": support_numbers, "support_numbers_in_paper": grounded,
            "capped": int(capped), "governing_thought": tree["governingThought"],
        })
    for name, rows in (("papers.csv", papers), ("leaves.csv", leaves)):
        with (root / "data" / name).open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(f"trees={len(papers)} leaves={len(leaves)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
