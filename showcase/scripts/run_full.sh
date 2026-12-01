#!/bin/sh
# Fetch every in-scope paper, then build a tree for each. Safe to rerun: both steps skip finished papers.
cd "$(dirname "$0")/.." || exit 1
python3 scripts/fetch_text.py . --all && python3 scripts/run_trees.py . --parallel 4
echo "FULL RUN EXIT $?"
