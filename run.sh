#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

python3 scripts/generate_seed.py --check
python3 -m unittest discover -s tests

if [[ "${1:-}" == "--serve" ]]; then
  exec python3 -m app.server
fi

echo "Done. Start the demo with: ./run.sh --serve"