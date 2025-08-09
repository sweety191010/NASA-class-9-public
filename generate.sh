#!/usr/bin/env bash
set -euo pipefail

ROOT="/workspace"
PDF_INPUT="${1:-$ROOT/Gravitation.pdf}"
OUTPUT_JSON="$ROOT/public/questions.json"

if [[ ! -f "$PDF_INPUT" ]]; then
  echo "Error: PDF not found at $PDF_INPUT" >&2
  echo "Usage: $0 /absolute/path/to/Gravitation.pdf" >&2
  exit 2
fi

# Create venv if needed
if [[ ! -d "$ROOT/.venv" ]]; then
  python3 -m venv "$ROOT/.venv"
fi
source "$ROOT/.venv/bin/activate"
python -m pip install --upgrade pip >/dev/null 2>&1
pip install --no-input -r "$ROOT/requirements.txt"

python "$ROOT/scripts/extract_questions_from_pdf.py" --input "$PDF_INPUT" --output "$OUTPUT_JSON"

echo "Done. Open $ROOT/public/index.html in a browser."