#!/usr/bin/env bash
# Show that the ML endpoint answers signed requests and refuses unsigned ones.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${AWS_REGION:?Set AWS_REGION}"
export AWS_PAGER=""
stack="${TRIAGE_STACK:-bank-triage}"
output=$(mktemp "${TMPDIR:-/tmp}/triage-inference.XXXXXX")
trap 'rm -f -- "$output"' EXIT

echo "== Signed request (AWS identity)"
aws sagemaker-runtime invoke-endpoint --endpoint-name "$stack" --content-type application/json \
  --body fileb://events/message.json "$output" >/dev/null
python3 -m json.tool "$output"

echo "== Unsigned request (expect HTTP 403)"
status=$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' \
  --data @events/message.json "https://runtime.sagemaker.$AWS_REGION.amazonaws.com/endpoints/$stack/invocations")
echo "HTTP $status"
test "$status" = 403
