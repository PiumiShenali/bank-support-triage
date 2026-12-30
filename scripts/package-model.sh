#!/usr/bin/env bash
# Train locally and build the same archive layout that SageMaker produces.
set -euo pipefail
cd "$(dirname "$0")/.."

version="${1:?Usage: bash scripts/package-model.sh MODEL_VERSION}"
[[ "$version" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || { echo "Invalid MODEL_VERSION" >&2; exit 2; }
dir="${TRIAGE_MODEL_DIR:-artifacts}"
TRIAGE_MODEL_DIR="$dir" TRIAGE_MODEL_VERSION="$version" "${PYTHON:-python}" src/train.py
tar -czf "$dir/model.tar.gz" -C "$dir" message_router.joblib model-version.txt
