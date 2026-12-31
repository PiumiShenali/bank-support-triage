# Technical decision note

**Use case.** Bank support messages are routed to one of six teams by a custom model, and a foundation model writes the handover note. The costliest error is a fraud report sent to the wrong team, and that shaped most decisions below.

**Architecture.** SageMaker Pipelines trains, evaluates and registers the model. GitHub Actions deploys it separately, so training a model can never change production. Training runs as a SageMaker processing job because the new account had no training-instance quota; the code, gate and registry are the same. A Lambda function runs the request workflow, because it needs no idle server and its IAM role limits it to one endpoint, one guardrail and one foundation model. The classifier is TF-IDF with logistic regression: it is quick and cheap to retrain and gives a confidence score.

**Registration and release criteria.** A candidate is registered only if it meets all three minimums on the held-out test split.

| Criterion | Minimum | Result | Why |
|---|---|---|---|
| Fraud recall | 0.90 | 0.954 | A missed fraud report causes direct loss |
| Macro F1 | 0.90 | 0.964 | Small teams count as much as large ones |
| Lowest team recall | 0.85 | 0.944 | No team may be quietly neglected |

Accuracy is reported but is not a criterion. In the failure test, a model trained on mislabelled fraud data still had 93.8% accuracy and passed macro F1, yet found only 58% of fraud messages; the gate rejected it. Passing models wait as `PendingManualApproval`. The deploy workflow refuses any package that is not approved. In use, predictions below 0.70 confidence go to a person. In cross-validation this routed 90% of messages automatically and cut wrongly routed fraud messages to 1.8%.

**Foundation model safety.** Code masks card numbers, PINs, emails, phones and account numbers before any AI call. A Bedrock guardrail then masks names and addresses and blocks abuse. My first live test showed a name passing through unmasked, because input masking must be enabled explicitly; I fixed the policy and added a check in code. If the guardrail cannot run, Bedrock is not called. The model's answer passes the guardrail again, then strict validation: exact JSON fields, length limits, no personal data, no links, no requests for secrets and no refund promises. Fraud urgency is always set to high by code. Logs hold decisions only, never customer text.

**Failure handling.** Calls have short timeouts and one retry. If Bedrock or the guardrail fails, routing continues with a fixed note. If the classifier fails or is unsure, the message goes to manual review. Unsafe or invalid output is withheld and replaced by the fixed note.

**Rollback.** Every package keeps its exact image digest and model file. To roll back, I would run the deploy workflow with the ARN of the previous approved version. I would verify it in three ways: the workflow's test call returns the old `modelVersion`, the endpoint is `InService`, and a known fraud message still routes to the fraud team. I would then set the faulty package to `Rejected` so it cannot be redeployed.

**Limits.** The data is public English text, not real bank traffic. Pattern masking can miss unusual formats, which is why there are two layers. The thresholds would need agreement from the bank's fraud team.
