#!/usr/bin/env bash
# Deploy the triage function and guardrail.
# Usage: bash scripts/deploy-app.sh [none|bedrock_unavailable|guardrail_unavailable|classifier_unavailable|unsafe_output|invalid_output]
set -euo pipefail
cd "$(dirname "$0")/.."
: "${AWS_REGION:?Set AWS_REGION}"
export AWS_PAGER=""
stack="${TRIAGE_STACK:-bank-triage}"
fault="${1:-none}"
rm -rf app/__pycache__
packaged=$(mktemp "${TMPDIR:-/tmp}/triage-app.XXXXXX")
trap 'rm -f -- "$packaged"' EXIT

bucket=$(aws cloudformation describe-stacks --stack-name "$stack-assets" \
  --query "Stacks[0].Outputs[?OutputKey=='ArtifactBucket'].OutputValue | [0]" --output text)
aws cloudformation package --template-file infra/app.yaml --s3-bucket "$bucket" \
  --s3-prefix app-code --output-template-file "$packaged" >/dev/null
aws cloudformation deploy --template-file "$packaged" --stack-name "$stack-app" \
  --capabilities CAPABILITY_IAM --no-fail-on-empty-changeset \
  --parameter-overrides "EndpointName=$stack" "FaultInjection=$fault" "GuardrailRevision=$(sha256sum infra/app.yaml | cut -c1-12)"
echo "Deployed $stack-app with fault injection: $fault"
