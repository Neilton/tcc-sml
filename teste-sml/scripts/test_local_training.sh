#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"
exec bash scripts/run_pipeline.sh "$@"
