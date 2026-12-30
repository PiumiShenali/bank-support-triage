#!/usr/bin/env bash
# Delete everything this project created. Collect your evidence first.
set -euo pipefail
: "${AWS_REGION:?Set AWS_REGION}"
: "${TRIAGE_ACCOUNT_ID:?Set TRIAGE_ACCOUNT_ID}"
export AWS_PAGER=""
stack="${TRIAGE_STACK:-bank-triage}"
account=$(aws sts get-caller-identity --query Account --output text)
[[ "$account" == "$TRIAGE_ACCOUNT_ID" ]] || { echo "Wrong AWS account." >&2; exit 2; }

echo "This permanently deletes the $stack endpoint, app, models, pipeline, images and bucket in account $account."
read -r -p "Type $stack to continue: " answer
[[ "$answer" == "$stack" ]] || { echo "Cancelled."; exit 1; }

exists() { aws cloudformation describe-stacks --stack-name "$1" >/dev/null 2>&1; }
remove() {
  exists "$1" || return 0
  echo "Deleting $1"
  aws cloudformation delete-stack --stack-name "$1"
  aws cloudformation wait stack-delete-complete --stack-name "$1"
}
# The endpoint costs money while it exists, so it goes first.
remove "$stack"
remove "$stack-app"
remove "$stack-pipeline"
if exists "$stack-registry"; then
  for package in $(aws sagemaker list-model-packages --model-package-group-name "$stack-registry" \
      --query 'ModelPackageSummaryList[].ModelPackageArn' --output text); do
    [[ "$package" == None ]] || aws sagemaker delete-model-package --model-package-name "$package"
  done
fi
remove "$stack-registry"
remove "$stack-github-iam"
if exists "$stack-assets"; then
  bucket=$(aws cloudformation describe-stacks --stack-name "$stack-assets" \
    --query "Stacks[0].Outputs[?OutputKey=='ArtifactBucket'].OutputValue | [0]" --output text)
  if [[ -n "$bucket" && "$bucket" != None ]]; then aws s3 rm "s3://$bucket" --recursive --quiet; fi
fi
remove "$stack-assets"
remove "$stack-studio"
echo "Done. Endpoints still present with this name (should be empty):"
aws sagemaker list-endpoints --name-contains "$stack" --query 'Endpoints[].EndpointName' --output text
