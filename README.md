# Safe triage of bank support messages

A bank support message comes in. A custom ML model on **Amazon SageMaker AI** picks the team that should handle it, and a foundation model on **Amazon Bedrock** writes a short handover note. Personal data is masked first, unsafe output is withheld, and people take over when the system is unsure or a service is down.

![Architecture](docs/architecture.png)

## Documents
- [Proposal](docs/proposal.md)
- [Technical decision note](docs/decision-note.md) (one page)
- [Run guide](docs/run-guide.md): local tests, AWS deployment, clean-up
- [Demo script](docs/demo-script.md)
- [Evidence index](evidence/README.md), organised by marking criterion
- [Reused code and data](NOTICE.md)

## Quick start (local, no AWS account needed)
```bash
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q          # safety and release tests, with AWS replaced by fakes
bash scripts/gate-test.sh    # a good model passes the release gate, a bad one is rejected
```

## Results on the held-out test split (3,079 messages)
| Metric | Good candidate | Bad candidate (mislabelled fraud data) | Minimum |
|---|---|---|---|
| Fraud recall | 0.954 | **0.583** | 0.90 |
| Macro F1 | 0.964 | 0.919 | 0.90 |
| Lowest team recall | 0.944 | **0.583** | 0.85 |
| Accuracy (information only) | 0.965 | 0.938 | none |
| Gate decision | May be registered | Rejected | |

## Layout
| Folder | Contents |
|---|---|
| `src/` | Training, evaluation, release gate and model server |
| `app/` | Triage workflow: masking, AWS clients, output validation |
| `infra/` | CloudFormation templates |
| `scripts/` | Pipeline, deployment, testing, evidence and clean-up commands |
| `config/` | Release criteria and the intent-to-team mapping |
| `data/`, `events/` | Dataset and invented test messages |
| `.github/workflows/` | CI, and the separate deployment of approved models |

No keys or passwords are stored here. GitHub gets short-lived AWS credentials through OIDC.
