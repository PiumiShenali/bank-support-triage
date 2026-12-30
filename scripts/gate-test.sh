#!/usr/bin/env bash
# Local test of the registration gate: a good candidate passes, a bad one is rejected.
set -euo pipefail
cd "$(dirname "$0")/.."
python="${PYTHON:-python}"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/triage-gate.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT

candidate() { # version, data file
  TRIAGE_DATA_PATH="$2" TRIAGE_MODEL_DIR="$scratch/$1" PYTHON="$python" \
    bash scripts/package-model.sh "$1"
  "$python" src/evaluate.py --model "$scratch/$1/model.tar.gz" --data "$2" \
    --report "evidence/local/evaluation-$1.json" >/dev/null
}

echo "== Candidate trained on the correct data"
candidate good-candidate data/messages.csv
"$python" src/gate.py evidence/local/evaluation-good-candidate.json

echo "== Candidate trained after a labelling mistake"
"$python" scripts/corrupt_labels.py "$scratch/corrupt.csv"
candidate bad-candidate "$scratch/corrupt.csv"
status=0
"$python" src/gate.py evidence/local/evaluation-bad-candidate.json || status=$?
if [[ "$status" != 3 ]]; then
  echo "TEST FAILED: the gate should have rejected the bad candidate." >&2
  exit 1
fi
echo "TEST PASSED: the good candidate passed and the bad candidate was rejected."
