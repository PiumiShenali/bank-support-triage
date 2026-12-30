#!/usr/bin/env bash
# Send one message file through the deployed workflow. The CLI signs the call with your AWS identity.
set -euo pipefail
cd "$(dirname "$0")/.."
file="${1:?Usage: bash scripts/submit.sh events/FILE.json}"
: "${AWS_REGION:?Set AWS_REGION}"
export AWS_PAGER=""
output=$(mktemp "${TMPDIR:-/tmp}/triage-result.XXXXXX")
trap 'rm -f -- "$output"' EXIT
aws lambda invoke --function-name "${TRIAGE_STACK:-bank-triage}-app" \
  --cli-binary-format raw-in-base64-out --cli-read-timeout 130 --payload "file://$file" "$output" >/dev/null
python3 -m json.tool "$output"
