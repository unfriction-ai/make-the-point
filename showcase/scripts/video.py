#!/usr/bin/env python3
"""Build the showcase video from the charts and the data files. Every number on a slide is read from a file.

Usage: video.py <showcase dir> [--tree 2611.00651]
Writes video/slides/NN-*.png (1920x1080, slide above a subtitle strip), video/slides.json and video/make-the-point-showcase.mp4.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, STRIP = 1920, 1080, 120
INK, INK2, SURFACE, STRIP_BG, GRID = "#191919", "#666666", "#ffffff", "#191919", "#e7e7e7"
BLUE, YELLOW, RED = "#257de0", "#f2a600", "#ec4647"
COLOR = {"supported": BLUE, "weak": YELLOW, "unsupported": RED}
FONT = "/System/Library/Fonts/HelveticaNeue.ttc"
FADE = 0.6


def font(size: int, bold: bool = False):
    return ImageFont.truetype(FONT, size, index=1 if bold else 0)


def canvas():
    img = Image.new("RGB", (W, H - STRIP), SURFACE)
    return img, ImageDraw.Draw(img)


def wrap(draw, text: str, fnt, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    return lines + [line] if line else lines


def block(draw, xy, text, fnt, width, fill=INK, gap=1.3) -> int:
    x, y = xy
    for line in wrap(draw, text, fnt, width):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += int(fnt.size * gap)
    return y


def finish(root: Path, index: int, name: str, body: Image.Image, subtitle: str) -> Path:
    frame = Image.new("RGB", (W, H), STRIP_BG)
    frame.paste(body, (0, 0))
    draw = ImageDraw.Draw(frame)
    fnt = font(36)
    draw.text(((W - draw.textlength(subtitle, font=fnt)) / 2, H - STRIP + (STRIP - 44) / 2), subtitle, font=fnt, fill="#ffffff")
    path = root / "video/slides" / f"{index:02d}-{name}.png"
    frame.save(path)
    return path


def chart_body(root: Path, name: str) -> Image.Image:
    img, _ = canvas()
    chart = Image.open(root / "charts" / f"{name}.png").convert("RGB")
    scale = (H - STRIP) / chart.height
    chart = chart.resize((int(chart.width * scale), H - STRIP), Image.LANCZOS)
    img.paste(chart, ((W - chart.width) // 2, 0))
    return img


def funnel_body(counts: dict) -> Image.Image:
    img, draw = canvas()
    draw.text((100, 80), "One month of the arXiv software-engineering listing", font=font(54, True), fill=INK)
    draw.text((100, 160), "cs.SE, November 2026, cross-lists included", font=font(32), fill=INK2)
    rows = [("papers listed", counts["listed"]), ("about AI or agents", counts["in_scope"]), ("argument trees built", counts["trees"])]
    top = max(v for _, v in rows)
    y = 300
    for label, value in rows:
        width = int(1300 * value / top)
        draw.rounded_rectangle((100, y, 100 + width, y + 90), radius=6, fill=BLUE)
        draw.text((100 + width + 30, y + 8), f"{value:,}", font=font(60, True), fill=INK)
        draw.text((100, y + 104), label, font=font(32), fill=INK2)
        y += 200
    return img


def tree_body(root: Path, tree_id: str, title: str) -> Image.Image:
    tree = json.loads((root / "trees" / f"{tree_id}.json").read_text())
    img, draw = canvas()
    draw.text((100, 50), "One paper, read as an argument tree: " + textwrap.shorten(title, 80, placeholder=" ..."), font=font(30), fill=INK2)
    y = block(draw, (100, 110), tree["governingThought"], font(40, True), 1700)
    y += 30
    shown_gap = False
    for key in tree["keyLine"]:
        y = block(draw, (140, y), key["claim"], font(30, True), 1640)
        x = 140
        leaves = key.get("children", [key])
        for leaf in leaves:
            status = "supported" if "evidenceGap" not in leaf else ("weak" if leaf.get("support") else "unsupported")
            draw.ellipse((x, y + 8, x + 26, y + 34), fill=COLOR[status])
            x += 40
        draw.text((x + 10, y + 4), f"{len(leaves)} leaf claim{'' if len(leaves) == 1 else 's'}", font=font(26), fill=INK2)
        y += 52
        if not shown_gap:
            for leaf in leaves:
                if "evidenceGap" in leaf and y < 700:
                    y = block(draw, (180, y), leaf["claim"], font(26), 1560)
                    y = block(draw, (180, y + 4), f"Weak support. {leaf['evidenceGap']}", font(26), 1560, fill="#8a5a00") + 6
                    shown_gap = True
                    break
        y += 18
    ly = H - STRIP - 60
    x = 100
    for status, label in (("supported", "backed by the paper"), ("weak", "weak support"), ("unsupported", "unsupported")):
        draw.ellipse((x, ly, x + 26, ly + 26), fill=COLOR[status])
        draw.text((x + 38, ly - 3), label, font=font(26), fill=INK2)
        x += 80 + int(draw.textlength(label, font=font(26)))
    return img


def trust_body(agree: dict, audit: dict) -> Image.Image:
    img, draw = canvas()
    draw.text((100, 80), "How far to trust the trees", font=font(54, True), fill=INK)
    draw.text((100, 160), f"Checked on {agree['papers']} papers run twice, and {len(audit['trees'])} trees read against their paper line by line", font=font(32), fill=INK2)
    tiles = [
        (f"{audit['support_lines_found_in_paper']} of {audit['support_lines_checked']}", f"support lines found in the paper, in {len(audit['trees'])} audited trees"),
        (f"{agree['flag_agreement_pct']:.0f}%", f"of claims matched across two runs get the same flag. {agree['matched_pct_of_a']:.0f}% could be matched"),
        (f"{agree['paper_share_abs_diff_median_pts']:.0f} points", "typical shift in one paper's flagged share between runs"),
    ]
    x = 100
    for value, label in tiles:
        draw.text((x, 340), value, font=font(96, True), fill=INK)
        block(draw, (x, 470), label, font(32), 480, fill=INK2)
        x += 590
    block(draw, (100, 700), "Read the corpus-level numbers. Do not rank single papers by their flags.", font(40), 1700)
    return img


def end_body(head: dict) -> Image.Image:
    img, draw = canvas()
    draw.text((100, 120), "Make the Point", font=font(84, True), fill=INK)
    block(draw, (100, 250), f"{head['total_paper_hours']:,.0f} hours of papers. {head['total_tree_hours']:,.0f} hours of argument trees.", font(54), 1700)
    draw.rounded_rectangle((100, 480, 1300, 590), radius=10, fill="#f3f3f3")
    draw.text((130, 506), "/make-the-point <paper, link or text>", font=ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", 44), fill=INK)
    draw.text((100, 640), "github.com/unfriction-ai/make-the-point", font=font(36), fill=INK2)
    return img


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--tree", default="2611.00651")
    args = ap.parse_args()
    root = args.root
    (root / "video/slides").mkdir(parents=True, exist_ok=True)
    for old in (root / "video/slides").glob("*.png"):
        old.unlink()
    head = lambda name: json.loads((root / "charts" / f"{name}.json").read_text())["headline"]
    corpus = [json.loads(line) for line in (root / "data/corpus.jsonl").open(encoding="utf-8")]
    titles = {p["id"]: p["title"] for p in corpus}
    counts = {"listed": len(corpus), "in_scope": sum(p["in_scope"] for p in corpus), "trees": len(list((root / "trees").glob("*.json")))}
    agree = json.loads((root / "data/agreement.json").read_text())["summary"]
    audit = json.loads((root / "data/audit.json").read_text())
    h1, h2, h3, h4, h6 = (head(n) for n in ("1-reading-time", "2-evidence-status", "3-tree-size", "4-flag-by-role", "6-length-vs-tree"))
    bars = lambda name: json.loads((root / "charts" / f"{name}.json").read_text())["bars"]
    role = {b["role"]: b["flagged_pct"] for b in bars("4-flag-by-role")}
    themes = [b["theme"].lower() for b in bars("5-gap-themes") if b["theme"] != "No keyword matched"][:2]
    growth = h6["longest_fifth_tree_words"] / h6["shortest_fifth_tree_words"]
    plan = [
        ("corpus", funnel_body(counts), f"{counts['trees']:,} papers on AI and agents, each turned into an argument tree.", 7),
        ("tree", tree_body(root, args.tree, titles[args.tree]), "A tree states the paper's point, its reasons, and where the evidence is thin.", 14),
        ("reading-time", chart_body(root, "1-reading-time"), f"By word count, the tree is {h1['median_tree_minutes']:.1f} minutes of reading against {h1['median_paper_minutes']:.1f}.", 12),
        ("tree-size", chart_body(root, "3-tree-size"), f"A whole paper's argument fits in about {h3['median_leaves']:.0f} leaf claims.", 11),
        ("length", chart_body(root, "6-length-vs-tree"), f"Long papers do not make long trees. The tree grows {growth:.1f} times.", 11),
        ("evidence", chart_body(root, "2-evidence-status"), f"The skill flags about {h2['flagged_pct']:.0f} in 100 leaf claims as weakly backed.", 14),
        ("role", chart_body(root, "4-flag-by-role"), f"{role['reason']:.0f}% of reasoning steps are flagged, against {role['evidence']:.0f}% of evidence claims.", 11),
        ("gaps", chart_body(root, "5-gap-themes"), f"Top named gaps: {themes[0]}; {themes[1]}.", 12),
        ("trust", trust_body(agree, audit), "Checked on a 50-paper pilot. Single flags can change between runs.", 11),
        ("end", end_body(h1), f"By word count, about {h1['total_tree_hours'] / 8:.0f} working days of reading instead of {h1['total_paper_hours'] / 8:.0f}.", 7),
    ]
    slides = []
    for i, (name, body, subtitle, hold) in enumerate(plan, 1):
        path = finish(root, i, name, body, subtitle)
        slides.append({"file": path.name, "subtitle": subtitle, "hold_seconds": hold})
    (root / "video/slides.json").write_text(json.dumps(slides, indent=1))
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for s in slides:
        cmd += ["-loop", "1", "-t", str(s["hold_seconds"] + FADE), "-i", str(root / "video/slides" / s["file"])]
    chain, offset, last = [], 0.0, "[0:v]"
    for i in range(1, len(slides)):
        offset += slides[i - 1]["hold_seconds"]
        out = f"[v{i}]"
        chain.append(f"{last}[{i}:v]xfade=transition=fade:duration={FADE}:offset={offset:.2f}{out}")
        last = out
    out_path = root / "video/make-the-point-showcase.mp4"
    cmd += ["-filter_complex", ";".join(chain), "-map", last, "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "18", str(out_path)]
    subprocess.run(cmd, check=True)
    print(f"slides={len(slides)} planned_seconds={sum(s['hold_seconds'] for s in slides) + FADE} -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
