# Evidence index

"Ready" items are in this repository. "To add" items need your own AWS and GitHub run.

| Criterion | Marks | Evidence | State |
|---|---|---|---|
| Automated cloud ML pipeline | 10 | [pipeline definition](../scripts/pipeline-definition.py), [template](../infra/pipeline.yaml); screenshot of the graph, `aws/pipeline-steps-*.json` | To add |
| Registration gate and failure test | 10 | [local test output](local/gate-test.txt), [good report](local/evaluation-good-candidate.json), [bad report](local/evaluation-bad-candidate.json), [criteria](../config/release_criteria.json) | Ready |
| Registry, versioning and approval | 10 | Screenshot of the approved version, `aws/model-packages.json`, output of the blocked deployment | To add |
| Separate CI/CD deployment | 10 | [workflow](../.github/workflows/deploy-approved.yml); link to the successful run | To add |
| Authenticated inference | 7 | Output of `verify-inference.sh`, `aws/endpoint.json` | To add |
| Rollback strategy | 3 | [Decision note](../docs/decision-note.md) | Ready |
| Foundation model integration | 10 | Output of `submit.sh events/message.json` | To add |
| Output validation | 8 | [rules](../app/validation.py), [tests](local/unit-tests.txt) | Ready |
| Sensitive data protection | 8 | [masking](../app/pii.py), [tests](local/unit-tests.txt); live output for `message-pii.json` | Live output to add |
| Output safety and guardrails | 8 | [guardrail](../infra/app.yaml), [tests](local/unit-tests.txt); live `unsafe_output` result | Live output to add |
| Safe failure handling | 6 | [workflow code](../app/triage.py), [tests](local/unit-tests.txt); live `bedrock_unavailable` result | Live output to add |
| Architecture diagram | 3 | [diagram](../docs/architecture.png) | Ready |
| Repository and instructions | 3 | [README](../README.md), [run guide](../docs/run-guide.md) | Ready |
| Demonstration and evidence | 4 | Video link | To add |

Also available: [routing threshold comparison](local/threshold-comparison.md).

**Demo video:** _add link_  
**CI run:** _add link_  
**Deployment run:** _add link_
