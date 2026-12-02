#!/usr/bin/env bash
# Placeflow Invariant Shell Guard
set -euo pipefail

python3 "$(dirname "$0")/check-placeflow-clean.py" "$@"
