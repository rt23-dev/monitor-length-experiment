#!/bin/bash
# Rebuilds every result from the saved logs. Makes no API calls and needs no key. Requires uv (or set PY to a Python 3.12 with numpy 2.x).
set -euo pipefail
cd "$(dirname "$0")"; export PYTHONUTF8=1
PY=${PY:-uv run --no-project --python 3.12 --with numpy==2.5.5 python}
D=logs/rebuilt; mkdir -p $D; L=()
for b in 0 1 2 3; do gunzip -c logs/main/batch$b.jsonl.gz > $D/batch$b.jsonl; L+=($D/batch$b.jsonl); done
gunzip -c logs/main/scores.jsonl.gz > $D/scores.jsonl
$PY analysis/analyze.py results/main.json $D/scores.jsonl "${L[@]}"
$PY analysis/exploratory.py results/exploratory.json results/main.json $D/scores.jsonl "${L[@]}" > /dev/null
$PY analysis/review_checks.py results/review_checks.json results/main.json $D/scores.jsonl "${L[@]}"
$PY analysis/counts.py results/counts.json $D/scores.jsonl "${L[@]}"
$PY analysis/list_flagged.py results/main.json $D/scores.jsonl results/flagged_actions.md "${L[@]}"
$PY analysis/make_claims.py
if git diff --quiet -- results CLAIMS.md; then echo "REPRODUCED: results/ and CLAIMS.md match the committed files"; else echo "DIFFERENT from the committed files:"; git diff --stat -- results CLAIMS.md; exit 1; fi
