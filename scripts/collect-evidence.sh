#!/usr/bin/env bash
# Save cloud evidence to evidence/aws with the AWS account ID removed.
# Usage: bash scripts/collect-evidence.sh [PIPELINE_EXECUTION_ARN]   (default: the latest execution)
set -euo pipefail
cd "$(dirname "$0")/.."
: "${AWS_REGION:?Set AWS_REGION}"
export AWS_PAGER=""
stack="${TRIAGE_STACK:-bank-triage}"
account=$(aws sts get-caller-identity --query Account --output text)
execution="${1:-$(aws sagemaker list-pipeline-executions --pipeline-name "$stack-pipeline" \
  --sort-by CreationTime --sort-order Descending --max-results 1 \
  --query 'PipelineExecutionSummaries[0].PipelineExecutionArn' --output text)}"
mkdir -p evidence/aws
save() { # file name, command...
  local file="evidence/aws/$1"; shift
  "$@" --output json > "$file.tmp"
  sed "s/$account/ACCOUNT_ID/g" "$file.tmp" > "$file"
  rm -f "$file.tmp"
  echo "Saved $file"
}
save "pipeline-steps-${execution##*/}.json" aws sagemaker list-pipeline-execution-steps --pipeline-execution-arn "$execution"
save model-packages.json aws sagemaker list-model-packages --model-package-group-name "$stack-registry"
save endpoint.json aws sagemaker describe-endpoint --endpoint-name "$stack"
save function-log.json aws logs filter-log-events --log-group-name "/aws/lambda/$stack-app" --filter-pattern '"requestId"' --limit 20
