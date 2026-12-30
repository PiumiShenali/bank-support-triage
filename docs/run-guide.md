# Run guide

Work through the steps in order. Steps 3 to 8 cost money; do them in one sitting and finish with step 9.

## 1. Before you start
- An AWS account, with an IAM identity allowed to create the resources in `infra/`. Use the Region of your AWS project, for example `ap-south-1`.
- AWS CLI v2, Docker (running), Python 3.13, Git and a Bash shell. On Windows, use WSL.
- In **Service Quotas > Amazon SageMaker**, check you have at least 1 of: `ml.t3.medium for processing job usage`, `ml.t2.medium for endpoint usage`. New accounts may have 0, and an increase can take time, so **check this first**.
- In the Amazon Bedrock console, confirm you can use Claude Haiku 4.5. A new account may have to submit a short use-case form.
- Set a budget alert in AWS Billing.

## 2. Test locally (free)
```bash
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
bash scripts/gate-test.sh
```

## 3. Push to your own GitHub repository
Use the branch name `main`. The CI workflow starts by itself; check that both jobs pass.

## 4. Run the cloud pipeline
```bash
export AWS_PROFILE=your-profile AWS_REGION=ap-south-1 TRIAGE_ACCOUNT_ID=your-account-id
bash scripts/start-pipeline.sh v1
```
Training runs in a SageMaker processing job by default. If your account has a training quota, `export TRIAGE_TRAINING_MODE=training` uses a training job (`ml.t3.large`) instead.

Keep the pipeline execution ARN it prints. To see the graph: **SageMaker AI console > Domains > bank-triage-studio > User profiles > triage-reviewer > Launch > Studio**, then **Pipelines**.
**Screenshot:** the finished graph with every step green.

Optional but strong evidence, the gate failing in the cloud (it costs one more short run):
```bash
aws sagemaker start-pipeline-execution --pipeline-name bank-triage-pipeline \
  --pipeline-parameters Name=MinimumFraudSecurityRecall,Value=0.99
```
**Screenshot:** `CheckReleaseCriteria` leading to `RejectCandidate`, with nothing new registered.

## 5. Review and approve the model
```bash
package_arn=$(aws sagemaker list-model-packages --model-package-group-name bank-triage-registry \
  --sort-by CreationTime --sort-order Descending --query 'ModelPackageSummaryList[0].ModelPackageArn' --output text)
echo "$package_arn"
```
Try to deploy it before approval, to show that it is blocked: `bash scripts/deploy-approved.sh "$package_arn"`. Then approve it in Studio (**Models > Registered models**), or with:
```bash
aws sagemaker update-model-package --model-package-arn "$package_arn" \
  --model-approval-status Approved --approval-description "Evaluation report reviewed; all criteria met"
```
**Screenshot:** the approved version in the registry.

## 6. Deploy through GitHub Actions
Set up keyless access once. Replace `OWNER/REPO`; this uses the GitHub CLI.
```bash
subject=$(gh api repos/OWNER/REPO --jq '"repo:\(.owner.login)@\(.owner.id)/\(.name)@\(.id):ref:refs/heads/main"')
bash scripts/setup-github-iam.sh "$subject"
```
An older repository (created before 15 July 2026) may use the subject `repo:OWNER/REPO:ref:refs/heads/main` instead.

In **GitHub > Settings > Secrets and variables > Actions > Variables**, add these from the printed outputs:

| Variable | Output |
|---|---|
| `AWS_DEPLOY_ROLE_ARN` | `GitHubDeployRoleArn` |
| `AWS_MODEL_EXECUTION_ROLE_ARN` | `ModelExecutionRoleArn` |
| `AWS_REGION` | `TriageRegion` |
| `TRIAGE_ACCOUNT_ID` | `TriageAccountId` |
| `TRIAGE_STACK` | `TriageStack` |

Then **Actions > Deploy approved model > Run workflow**, and paste the package ARN.
**Screenshot:** the green run showing the returned `modelVersion`.
```bash
bash scripts/verify-inference.sh   # signed request works, unsigned request gets HTTP 403
```

## 7. Deploy and test the workflow
```bash
bash scripts/deploy-app.sh
bash scripts/submit.sh events/message.json            # routed to fraud, note from the foundation model
bash scripts/submit.sh events/message-pii.json        # personal data masked
bash scripts/submit.sh events/message-ambiguous.json  # low confidence, goes to a person
bash scripts/submit.sh events/message-abusive.json    # blocked before the foundation model

bash scripts/deploy-app.sh bedrock_unavailable && bash scripts/submit.sh events/message.json
bash scripts/deploy-app.sh unsafe_output && bash scripts/submit.sh events/message.json
bash scripts/deploy-app.sh none
```
Save each result, for example with `| tee evidence/aws/pii.json`. Run `mkdir -p evidence/aws` first. The `unsafe_output` mode swaps in an invented unsafe answer; the real guardrail then has to catch it.

## 8. Record the demo and collect evidence
Follow [demo-script.md](demo-script.md), then:
```bash
bash scripts/collect-evidence.sh YOUR_PIPELINE_EXECUTION_ARN
```
Hide your account ID in screenshots. Fill in the links in [the evidence index](../evidence/README.md).

## 9. Delete everything
```bash
bash scripts/cleanup.sh
```
The endpoint is billed for every hour it exists, even when idle. Check afterwards that **SageMaker > Endpoints** is empty.

## If something fails
| Problem | Fix |
|---|---|
| `ResourceLimitExceeded` | Request the quota, or set `TRIAGE_TRAINING_INSTANCE_TYPE`, `TRIAGE_EVALUATION_INSTANCE_TYPE` or `TRIAGE_INSTANCE_TYPE` to a type you have, then start again with a new version name |
| Image tag already exists | Version names cannot be reused; use `v2` |
| Stack is in `ROLLBACK_COMPLETE` | Delete that one stack in CloudFormation, then retry |
| GitHub: `Not authorized to perform sts:AssumeRoleWithWebIdentity` | The OIDC subject is wrong; see step 6 |
| Result shows `bedrock_unavailable` | Check Bedrock model access for Claude Haiku 4.5 |
