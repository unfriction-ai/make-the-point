#!/usr/bin/env python3
"""Draw the charts from data/papers.csv and data/leaves.csv only.

Usage: charts.py <showcase dir>
Each chart writes charts/<name>.png and charts/<name>.json. The JSON holds every number the chart shows.
"""
from __future__ import annotations

import csv
import json
import re
import statistics as st
import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, INK2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
BLUE, BLUE_LIGHT, BLUE_DARK, YELLOW, RED, GRAY = "#257de0", "#84b9f3", "#0f4a96", "#f2a600", "#ec4647", "#c2c2c2"
STATUS = [("supported", "Backed by the paper", BLUE), ("weak", "Weak support", YELLOW), ("unsupported", "Unsupported", RED)]

GAP_THEMES = {
    "Single case or tiny sample": r"\b(single|one|only (one|two|three|\d+)|small|few|once|\d+ (participants|respondents|tasks|projects))\b",
    "Asserted, never measured": r"\b(no (measurement|experiment|data|evaluation|study|count|rate)|not (measured|evaluated|tested)|asserts?|asserted|reports? no|gives no|did not test|future work|unmeasured)\b",
    "Cause not isolated": r"\b(ablation|isolat\w+|confound\w*|causal|cause|cannot (be )?attribut\w+|not independent)\b",
    "Illustrative example only": r"\b(illustrative|worked example|anecdot\w+|wireframe|hypothetical|scenario)\b",
    "Weak statistics": r"\b(significan\w+|exploratory|underpowered|p ?[=<]|variance|spread|confidence interval|agreement)\b",
    "Authors' own judgment": r"\b(authors'? (own|interpretation|expectation|framing|judg\w+)|self-reported|interpretation|opinion)\b",
    "Tested on one model or dataset": r"\b(generali[sz]\w+|one model|single model|one (language|dataset|benchmark|project|configuration)|same (dataset|benchmark))\b",
}

plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 20, "text.color": INK,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1, "axes.axisbelow": True,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "xtick.major.size": 0, "ytick.major.size": 0,
})


def frame(title: str, subtitle: str, vocab: str):
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    fig.text(0.05, 0.93, title, fontsize=34, fontweight="bold", va="top")
    fig.text(0.05, 0.865, subtitle, fontsize=20, color=INK2, va="top")
    fig.text(0.05, 0.03, f"FT Visual Vocabulary: {vocab}", fontsize=14, color=INK2)
    return fig, fig.add_axes([0.07, 0.13, 0.86, 0.63])


def save(root: Path, fig, name: str, numbers: dict) -> None:
    fig.savefig(root / "charts" / f"{name}.png")
    plt.close(fig)
    (root / "charts" / f"{name}.json").write_text(json.dumps(numbers, indent=1, ensure_ascii=False))
    print(f"{name}: {json.dumps(numbers.get('headline', {}))}")


def reading_time(root, papers, n):
    rows = sorted(papers, key=lambda p: p["paper_minutes"])
    pm, tm = [p["paper_minutes"] for p in rows], [p["tree_minutes"] for p in rows]
    med_p, med_t = st.median(pm), st.median(tm)
    head = {"papers": n, "median_paper_minutes": round(med_p, 1), "median_tree_minutes": round(med_t, 1),
            "total_paper_hours": round(sum(pm) / 60, 1), "total_tree_hours": round(sum(tm) / 60, 1),
            "median_compression": round(st.median(p["compression"] for p in rows), 1), "words_per_minute": 238}
    fig, ax = frame(
        f"By word count, a {med_p:.0f}-minute paper becomes a {med_t:.1f}-minute argument tree",
        f"Estimated reading time at 238 words a minute, {n} papers, one row each. "
        f"All {n} papers take {head['total_paper_hours']:.0f} hours. All {n} trees take {head['total_tree_hours']:.1f}.",
        "Magnitude and change, dumbbell")
    y = np.arange(len(rows))
    dot = max(8, 70 * min(1, 50 / n))
    ax.hlines(y, tm, pm, color=GRID, linewidth=max(0.4, 2 * min(1, 50 / n)), zorder=1)
    ax.scatter(pm, y, s=dot, color=BLUE_LIGHT, edgecolor=SURFACE, linewidth=2 if n <= 60 else 0, zorder=3, label="Full paper")
    ax.scatter(tm, y, s=dot, color=BLUE_DARK, edgecolor=SURFACE, linewidth=2 if n <= 60 else 0, zorder=3, label="Argument tree")
    ax.set_xscale("log")
    ax.set_xticks([1, 2, 5, 10, 20, 50, 100], ["1", "2", "5", "10", "20", "50", "100"])
    ax.set_xlabel("Minutes to read (log scale)")
    ax.set_yticks([])
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", frameon=False, fontsize=18, markerscale=(70 / dot) ** 0.5)
    capped = sum(p["capped"] for p in rows)
    head["papers_capped_at_150k_chars"] = capped
    if capped:
        fig.text(0.95, 0.03, f"{capped} long papers were cut at 150,000 characters before reading, so their paper time is understated.", fontsize=14, color=INK2, ha="right")
    ax.annotate(f"median tree {med_t:.1f} min", (med_t, len(rows) - 1), xytext=(0, 16), textcoords="offset points", ha="center", fontsize=17, color=INK)
    ax.annotate(f"median paper\n{med_p:.0f} min", (med_p, len(rows) / 2), xytext=(60, 0), textcoords="offset points", ha="left", va="center", fontsize=17, color=INK)
    save(root, fig, "1-reading-time", {"headline": head, "rows": [{"paper": p["paper"], "paper_minutes": p["paper_minutes"], "tree_minutes": p["tree_minutes"]} for p in rows]})


def evidence_status(root, papers, n):
    tot = {k: sum(p[k] for p in papers) for k, _, _ in STATUS}
    leaves = sum(tot.values())
    flagged = tot["weak"] + tot["unsupported"]
    bins = [0] * 10
    for p in papers:
        bins[min((p["weak"] + p["unsupported"]) * 10 // p["leaves"], 9)] += 1
    head = {"papers": n, "leaves": leaves, **tot, "flagged": flagged, "flagged_pct": round(100 * flagged / leaves, 1),
            "papers_with_no_flag": sum(1 for p in papers if p["flagged_share"] == 0),
            "median_flagged_pct": round(100 * st.median(p["flagged_share"] for p in papers), 1)}
    shift = json.loads((root / "data/agreement.json").read_text())["summary"]["paper_share_abs_diff_median_pts"]
    head["repeat_run_shift_pts"] = shift
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    fig.text(0.05, 0.93, f"The skill flags {head['flagged_pct']:.0f}% of leaf claims as weak or unsupported", fontsize=34, fontweight="bold", va="top")
    fig.text(0.05, 0.865, f"Evidence status of {leaves:,} leaf claims from {n} papers, then the spread by paper. "
             f"In a 50-paper repeat run a paper's share moved about {shift:.0f} points.", fontsize=20, color=INK2, va="top")
    fig.text(0.05, 0.03, "FT Visual Vocabulary: Part-to-whole, stacked bar. Distribution, histogram", fontsize=14, color=INK2)
    top = fig.add_axes([0.07, 0.64, 0.86, 0.11])
    left = 0
    for key, label, color in STATUS:
        share = 100 * tot[key] / leaves
        top.barh([0], [share], left=left, height=0.8, color=color, edgecolor=SURFACE, linewidth=2)
        if share >= 9:
            top.text(left + share / 2, 0, f"{label}  {share:.0f}%", ha="center", va="center", fontsize=20,
                     color="#0b0b0b" if color == YELLOW else "#ffffff")
        else:
            top.annotate(f"{label} {share:.0f}%", (left + share / 2, 0.4), xytext=(0, 14), textcoords="offset points", ha="center", fontsize=18, color=INK)
        left += share
    top.set_xlim(0, 100)
    top.axis("off")
    ax = fig.add_axes([0.07, 0.13, 0.86, 0.40])
    x = np.arange(10)
    bars = ax.bar(x, bins, width=0.82, color=BLUE, edgecolor=SURFACE, linewidth=2)
    ax.bar_label(bars, labels=[str(b) if b else "" for b in bins], padding=4, fontsize=17, color=INK)
    ax.set_xticks(x, [f"{i * 10}-{i * 10 + 10}%" for i in range(10)])
    ax.set_xlabel("Share of a paper's leaf claims that are flagged")
    ax.set_ylabel("Papers")
    ax.grid(axis="x", visible=False)
    save(root, fig, "2-evidence-status", {"headline": head, "bins": bins, "rows": [{"paper": p["paper"], "supported": p["supported"], "weak": p["weak"], "unsupported": p["unsupported"]} for p in papers]})


def tree_size(root, papers, n):
    counts = Counter(p["leaves"] for p in papers)
    lo, hi = min(counts), max(counts)
    xs = list(range(lo, hi + 1))
    head = {"papers": n, "min_leaves": lo, "median_leaves": st.median(p["leaves"] for p in papers), "max_leaves": hi,
            "median_key_line": st.median(p["key_line"] for p in papers), "max_depth": max(p["depth"] for p in papers),
            "inductive": sum(p["logic"] == "inductive" for p in papers)}
    fig, ax = frame(
        f"A whole paper's argument fits in {lo} to {hi} leaf claims",
        f"Number of leaf claims per tree, {n} papers. The median tree has {head['median_key_line']:.0f} key-line points and {head['median_leaves']:.0f} leaf claims.",
        "Distribution, histogram")
    bars = ax.bar(xs, [counts.get(x, 0) for x in xs], width=0.8, color=BLUE, edgecolor=SURFACE, linewidth=2)
    ax.bar_label(bars, labels=[str(counts[x]) if counts.get(x) else "" for x in xs], padding=4, fontsize=17, color=INK)
    ax.set_xticks(xs)
    ax.set_xlabel("Leaf claims in the tree")
    ax.set_ylabel("Papers")
    ax.grid(axis="x", visible=False)
    save(root, fig, "3-tree-size", {"headline": head, "bars": {str(x): counts.get(x, 0) for x in xs}})


def flag_by_role(root, leaves, n):
    names = {"reason": "Reasoning steps", "evidence": "Evidence", "other": "Examples and rebuttals"}
    groups = {"reason": [], "evidence": [], "other": []}
    for leaf in leaves:
        groups[leaf["role"] if leaf["role"] in ("reason", "evidence") else "other"].append(leaf)
    data = []
    for role, mine in groups.items():
        flagged = sum(l["status"] != "supported" for l in mine)
        data.append({"role": role, "leaves": len(mine), "flagged": flagged, "flagged_pct": round(100 * flagged / len(mine), 1)})
    by = {d["role"]: d for d in data}
    ratio = by["reason"]["flagged_pct"] / by["evidence"]["flagged_pct"]
    data.sort(key=lambda d: (d["role"] == "other", -d["flagged_pct"]))
    fig, ax = frame(
        f"Reasoning steps are flagged {ratio:.1f} times as often as evidence" if ratio > 1 else "Evidence is flagged as often as reasoning steps",
        f"Share of leaf claims flagged weak or unsupported, by the role the claim plays in its tree, {len(leaves):,} leaf claims from {n} papers.",
        "Magnitude, ordered bar")
    y = np.arange(len(data))[::-1]
    colors = [GRAY if d["role"] == "other" else BLUE for d in data]
    bars = ax.barh(y, [d["flagged_pct"] for d in data], height=0.45, color=colors, edgecolor=SURFACE, linewidth=2)
    ax.bar_label(bars, labels=[f"{d['flagged_pct']:.0f}%  ({d['flagged']:,} of {d['leaves']:,})" for d in data], padding=10, fontsize=19, color=INK)
    ax.set_yticks(y, [names[d["role"]] for d in data], fontsize=21, color=INK)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Flagged share")
    ax.grid(axis="y", visible=False)
    ax.set_position([0.22, 0.13, 0.71, 0.63])
    save(root, fig, "4-flag-by-role", {"headline": {"leaves": len(leaves), "reason_to_evidence_ratio": round(ratio, 1)}, "bars": data})


def gap_themes(root, leaves, n):
    gaps = [l["gap"].lower() for l in leaves if l["gap"]]
    counts, unmatched = Counter(), 0
    for gap in gaps:
        hits = [name for name, pattern in GAP_THEMES.items() if re.search(pattern, gap)]
        counts.update(hits)
        unmatched += not hits
    data = [{"theme": k, "gaps": v, "pct": round(100 * v / len(gaps), 1)} for k, v in counts.most_common()]
    data.append({"theme": "No keyword matched", "gaps": unmatched, "pct": round(100 * unmatched / len(gaps), 1)})
    top = data[0]
    lead = {"Single case or tiny sample", "Asserted, never measured", "Cause not isolated"}
    title = ("Most named gaps: tiny samples, unmeasured assertions, causes not isolated"
             if {d["theme"] for d in data[:3]} == lead else "What the flagged claims are missing")
    fig, ax = frame(
        title,
        f"What the {len(gaps):,} flagged claims are missing, {n} papers. Themes come from keyword rules on the gap text, and one gap can match several.",
        "Ranking, ordered bar")
    y = np.arange(len(data))[::-1]
    colors = [BLUE] * (len(data) - 1) + [GRAY]
    bars = ax.barh(y, [d["gaps"] for d in data], height=0.5, color=colors, edgecolor=SURFACE, linewidth=2)
    ax.bar_label(bars, labels=[f"{d['gaps']:,}  ({d['pct']:.0f}%)" for d in data], padding=10, fontsize=19, color=INK)
    ax.set_yticks(y, [d["theme"] for d in data], fontsize=20, color=INK)
    ax.set_xlim(0, max(d["gaps"] for d in data) * 1.2)
    ax.set_xlabel("Flagged claims")
    ax.grid(axis="y", visible=False)
    fig.subplots_adjust()
    ax.set_position([0.26, 0.13, 0.67, 0.63])
    save(root, fig, "5-gap-themes", {"headline": {"gaps": len(gaps), "top_theme": top["theme"], "unmatched": unmatched}, "bars": data})


def length_vs_tree(root, papers, n):
    x = np.array([p["paper_words"] for p in papers])
    y = np.array([p["tree_words"] for p in papers])
    rank = lambda v: np.argsort(np.argsort(v))
    rho = float(np.corrcoef(rank(x), rank(y))[0, 1])
    order = np.argsort(x)
    short, long_ = order[: n // 5], order[-(n // 5):]
    head = {"papers": n, "spearman_rho": round(rho, 2),
            "shortest_fifth_paper_words": int(np.median(x[short])), "shortest_fifth_tree_words": int(np.median(y[short])),
            "longest_fifth_paper_words": int(np.median(x[long_])), "longest_fifth_tree_words": int(np.median(y[long_]))}
    ratio = head["longest_fifth_paper_words"] / head["shortest_fifth_paper_words"]
    growth = head["longest_fifth_tree_words"] / head["shortest_fifth_tree_words"]
    fig, ax = frame(
        f"Papers {ratio:.0f} times longer give trees only {growth:.1f} times longer",
        f"Words in the paper against words in its tree, {n} papers. Longest fifth of papers against shortest fifth, medians. Rank correlation {rho:.2f}.",
        "Correlation, scatterplot")
    ax.scatter(x, y, s=110 if n <= 60 else 45, color=BLUE, edgecolor=SURFACE, linewidth=2 if n <= 60 else 1)
    ax.set_xlabel("Words in the paper")
    ax.set_ylabel("Words in the tree")
    ax.set_ylim(0, max(y) * 1.15)
    ax.set_xlim(0, max(x) * 1.05)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:.0f}K" if v else "0"))
    save(root, fig, "6-length-vs-tree", {"headline": head, "points": [{"paper": p["paper"], "paper_words": p["paper_words"], "tree_words": p["tree_words"]} for p in papers]})


def load(path: Path, text: set[str]) -> list[dict]:
    rows = []
    for row in csv.DictReader(path.open(encoding="utf-8")):
        rows.append({k: (v if k in text else float(v) if "." in v else int(v)) for k, v in row.items()})
    return rows


def main(root: Path) -> int:
    papers = load(root / "data/papers.csv", {"paper", "title", "primary", "logic", "governing_thought"})
    leaves = load(root / "data/leaves.csv", {"paper", "leaf", "key", "role", "status", "gap"})
    n = len(papers)
    reading_time(root, papers, n)
    evidence_status(root, papers, n)
    tree_size(root, papers, n)
    flag_by_role(root, leaves, n)
    gap_themes(root, leaves, n)
    length_vs_tree(root, papers, n)
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
