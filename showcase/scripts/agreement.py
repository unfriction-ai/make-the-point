#!/usr/bin/env python3
"""Compare two independent runs of the skill on the same papers.

Usage: agreement.py <showcase dir> <run A folder> <run B folder> [--threshold 0.3]
Paper level needs no matching: flagged share and leaf count per paper in A against B.
Leaf level pairs each leaf in A with its most similar leaf in B (token overlap of claim plus support,
one-to-one, best pairs first) and keeps pairs at or above the threshold.
Writes data/agreement.json and data/agreement-pairs.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics as st
import sys
from pathlib import Path

STOP = set("the a an of to in and or for on with by is are was were be as at that this it its from than not no".split())
TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def tokens(node) -> set[str]:
    text = " ".join([node["claim"], *node.get("support", [])]).lower().replace(",", "")
    return {t for t in TOKEN.findall(text) if t not in STOP and len(t) > 1}


def leaves(tree) -> list[dict]:
    out, stack = [], list(tree["keyLine"])
    while stack:
        node = stack.pop()
        if "children" in node:
            stack += node["children"]
            continue
        status = "supported" if "evidenceGap" not in node else ("weak" if node.get("support") else "unsupported")
        out.append({"id": node["id"], "claim": node["claim"], "status": status, "tokens": tokens(node)})
    return out


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def kappa(pairs: list[tuple[bool, bool]]) -> float:
    n = len(pairs)
    agree = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return (agree - chance) / (1 - chance) if chance < 1 else 1.0


def spearman(x: list[float], y: list[float]) -> float:
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else 0.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--threshold", type=float, default=0.3)
    args = ap.parse_args()
    ids = sorted({p.stem for p in (args.root / args.a).glob("*.json")} & {p.stem for p in (args.root / args.b).glob("*.json")})
    paper_rows, pair_rows = [], []
    for pid in ids:
        la = leaves(json.loads((args.root / args.a / f"{pid}.json").read_text()))
        lb = leaves(json.loads((args.root / args.b / f"{pid}.json").read_text()))
        fa = sum(l["status"] != "supported" for l in la)
        fb = sum(l["status"] != "supported" for l in lb)
        paper_rows.append({"paper": pid, "leaves_a": len(la), "leaves_b": len(lb), "flagged_a": fa, "flagged_b": fb,
                           "share_a": fa / len(la), "share_b": fb / len(lb)})
        scored = sorted(((jaccard(x["tokens"], y["tokens"]), i, j) for i, x in enumerate(la) for j, y in enumerate(lb)), reverse=True)
        used_a, used_b = set(), set()
        for sim, i, j in scored:
            if sim < args.threshold:
                break
            if i in used_a or j in used_b:
                continue
            used_a.add(i)
            used_b.add(j)
            pair_rows.append({"paper": pid, "leaf_a": la[i]["id"], "leaf_b": lb[j]["id"], "similarity": round(sim, 3),
                              "status_a": la[i]["status"], "status_b": lb[j]["status"],
                              "claim_a": la[i]["claim"], "claim_b": lb[j]["claim"]})
    flags = [(r["status_a"] != "supported", r["status_b"] != "supported") for r in pair_rows]
    diffs = [abs(r["share_a"] - r["share_b"]) for r in paper_rows]
    total_a, total_b = sum(r["leaves_a"] for r in paper_rows), sum(r["leaves_b"] for r in paper_rows)
    summary = {
        "papers": len(ids), "threshold": args.threshold,
        "leaves_a": total_a, "leaves_b": total_b,
        "flagged_pct_a": round(100 * sum(r["flagged_a"] for r in paper_rows) / total_a, 1),
        "flagged_pct_b": round(100 * sum(r["flagged_b"] for r in paper_rows) / total_b, 1),
        "paper_share_spearman": round(spearman([r["share_a"] for r in paper_rows], [r["share_b"] for r in paper_rows]), 2),
        "paper_share_abs_diff_median_pts": round(100 * st.median(diffs), 1),
        "paper_share_abs_diff_p90_pts": round(100 * sorted(diffs)[int(0.9 * len(diffs)) - 1], 1),
        "papers_within_10_pts": sum(d <= 0.10 for d in diffs),
        "leaf_count_abs_diff_median": st.median(abs(r["leaves_a"] - r["leaves_b"]) for r in paper_rows),
        "matched_pairs": len(pair_rows),
        "matched_pct_of_a": round(100 * len(pair_rows) / total_a, 1),
        "matched_pct_of_b": round(100 * len(pair_rows) / total_b, 1),
        "flag_agreement_pct": round(100 * sum(a == b for a, b in flags) / len(flags), 1),
        "flag_kappa": round(kappa(flags), 2),
        "both_flagged": sum(a and b for a, b in flags), "only_a_flagged": sum(a and not b for a, b in flags),
        "only_b_flagged": sum(b and not a for a, b in flags), "neither_flagged": sum(not a and not b for a, b in flags),
        "exact_status_agreement_pct": round(100 * sum(r["status_a"] == r["status_b"] for r in pair_rows) / len(pair_rows), 1),
    }
    (args.root / "data/agreement.json").write_text(json.dumps({"summary": summary, "papers": paper_rows}, indent=1))
    with (args.root / "data/agreement-pairs.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(pair_rows[0]))
        writer.writeheader()
        writer.writerows(pair_rows)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
