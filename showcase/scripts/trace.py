#!/usr/bin/env python3
"""Recompute every chart's numbers straight from trees/*.json and the paper text, and compare with charts/*.json.

Usage: trace.py <showcase dir>. Exit 0 only when every number matches. Shares no code with metrics.py or charts.py.
"""
import json
import re
import statistics as st
import sys
from pathlib import Path

root = Path(sys.argv[1])
chart = lambda name: json.loads((root / "charts" / f"{name}.json").read_text())
W = lambda s: len(s.split())
trees = {p.stem: json.loads(p.read_text()) for p in sorted((root / "trees").glob("*.json"))}
ledger_valid = {r["id"] for r in map(json.loads, (root / "trees/ledger.jsonl").open()) if r["valid"]}
per, leaves = {}, []
for pid, t in trees.items():
    stack, mine, tw = [(n, 1) for n in t["keyLine"]], [], W(t["governingThought"]) + sum(map(W, t.get("notes", [])))
    while stack:
        n, d = stack.pop()
        tw += W(n["claim"]) + sum(map(W, n.get("support", []))) + W(n.get("evidenceGap", ""))
        if "children" in n:
            stack += [(c, d + 1) for c in n["children"]]
        else:
            s = "supported" if "evidenceGap" not in n else ("weak" if n.get("support") else "unsupported")
            mine.append({"role": n["role"], "status": s, "gap": n.get("evidenceGap", "")})
    pw = W((root / "data/papers" / pid / "paper.txt").read_text())
    per[pid] = {"leaves": len(mine), "pm": round(pw / 238, 2), "tm": round(tw / 238, 2), "pw": pw, "tw": tw,
                **{k: sum(l["status"] == k for l in mine) for k in ("supported", "weak", "unsupported")}}
    leaves += mine
bad = []
def eq(label, got, want):
    ok = got == want
    print(f"{'ok  ' if ok else 'FAIL'} {label}: chart={got} trees={want}")
    if not ok:
        bad.append(label)
eq("trees on disk equal valid ledger ids", sorted(trees), sorted(ledger_valid))
c = chart("1-reading-time")
eq("1 rows", {r["paper"]: (r["paper_minutes"], r["tree_minutes"]) for r in c["rows"]}, {k: (v["pm"], v["tm"]) for k, v in per.items()})
eq("1 median paper minutes", c["headline"]["median_paper_minutes"], round(st.median(v["pm"] for v in per.values()), 1))
eq("1 median tree minutes", c["headline"]["median_tree_minutes"], round(st.median(v["tm"] for v in per.values()), 1))
eq("1 total paper hours", c["headline"]["total_paper_hours"], round(sum(v["pm"] for v in per.values()) / 60, 1))
eq("1 total tree hours", c["headline"]["total_tree_hours"], round(sum(v["tm"] for v in per.values()) / 60, 1))
c = chart("2-evidence-status")
eq("2 rows", {r["paper"]: (r["supported"], r["weak"], r["unsupported"]) for r in c["rows"]}, {k: (v["supported"], v["weak"], v["unsupported"]) for k, v in per.items()})
flagged = sum(l["status"] != "supported" for l in leaves)
bins = [0] * 10
for v in per.values():
    bins[min((v["weak"] + v["unsupported"]) * 10 // v["leaves"], 9)] += 1
eq("2 bins", c["bins"], bins)
eq("2 leaves", c["headline"]["leaves"], len(leaves))
eq("2 flagged pct", c["headline"]["flagged_pct"], round(100 * flagged / len(leaves), 1))
eq("2 papers with no flag", c["headline"]["papers_with_no_flag"], sum(v["weak"] + v["unsupported"] == 0 for v in per.values()))
c = chart("3-tree-size")
hist = {}
for v in per.values():
    hist[str(v["leaves"])] = hist.get(str(v["leaves"]), 0) + 1
eq("3 bars", {k: v for k, v in c["bars"].items() if v}, hist)
c = chart("4-flag-by-role")
roles = {}
for l in leaves:
    r = roles.setdefault(l["role"] if l["role"] in ("reason", "evidence") else "other", [0, 0])
    r[0] += 1
    r[1] += l["status"] != "supported"
eq("4 bars", {b["role"]: (b["leaves"], b["flagged"], b["flagged_pct"]) for b in c["bars"]}, {k: (a, b, round(100 * b / a, 1)) for k, (a, b) in roles.items()})
c = c_gaps = chart("5-gap-themes")
eq("5 gaps", c["headline"]["gaps"], flagged)
eq("5 bars cover every gap at least once", sum(b["gaps"] for b in c["bars"]) >= flagged, True)
c = chart("6-length-vs-tree")
eq("6 points", {p["paper"]: (p["paper_words"], p["tree_words"]) for p in c["points"]}, {k: (v["pw"], v["tw"]) for k, v in per.items()})
themes = eval(re.search(r"GAP_THEMES = (\{.*?\n\})", (root / "scripts/charts.py").read_text(), re.S).group(1))
tally, unmatched = {}, 0
for l in leaves:
    if l["gap"]:
        hits = [k for k, pat in themes.items() if re.search(pat, l["gap"].lower())]
        unmatched += not hits
        for k in hits:
            tally[k] = tally.get(k, 0) + 1
tally["No keyword matched"] = unmatched
eq("5 bars", {b["theme"]: b["gaps"] for b in c_gaps["bars"]}, tally)
c = chart("3-tree-size")
eq("3 median leaves", c["headline"]["median_leaves"], st.median(v["leaves"] for v in per.values()))
c = chart("6-length-vs-tree")
order = sorted(per.values(), key=lambda v: v["pw"])
fifth = len(order) // 5
eq("6 shortest fifth", (c["headline"]["shortest_fifth_paper_words"], c["headline"]["shortest_fifth_tree_words"]), (int(st.median(v["pw"] for v in order[:fifth])), int(st.median(v["tw"] for v in order[:fifth]))))
eq("6 longest fifth", (c["headline"]["longest_fifth_paper_words"], c["headline"]["longest_fifth_tree_words"]), (int(st.median(v["pw"] for v in order[-fifth:])), int(st.median(v["tw"] for v in order[-fifth:]))))
print(f"\n{'ALL MATCH' if not bad else 'MISMATCH: ' + ', '.join(bad)} ({len(trees)} trees, {len(leaves)} leaves)")
sys.exit(1 if bad else 0)
