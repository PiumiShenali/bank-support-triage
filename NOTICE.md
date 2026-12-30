# Reused code and data

## Code adapted from the course workshop (MIT License)
Source: https://github.com/rav94/sagemaker-ai-signal-to-action-workshop

| File here | What changed |
|---|---|
| `src/train.py`, `src/dataset.py`, `src/evaluate.py` | New dataset and labels, published test split, balanced classes, fraud and per-team metrics |
| `src/serve.py` | Model file name only |
| `scripts/pipeline-definition.py` | Gate extended from one metric to three, read from a shared criteria file; optional training in a processing job |
| `scripts/start-pipeline.sh`, `scripts/setup-github-iam.sh`, `scripts/smoke-containers.sh` | Names and paths; gate check added to the container test |
| `scripts/deploy-approved.sh`, `.github/workflows/deploy-approved.yml` | Live rollback drill removed, previous release and run summary recorded |
| `infra/assets.yaml`, `pipeline.yaml`, `registry.yaml`, `studio.yaml`, `serving.yaml`, `github-deploy-iam.yaml` | Names; drill alarm and its permissions removed |
| `Dockerfile` | Names |

The idea of a guardrail with fault modes for demonstrations comes from the companion workshop,
https://github.com/rav94/ai-signal-insight-action-workshop. Its code was not copied.

## New in this project
- `app/`: two-layer data masking, triage workflow, output validation and safe fallbacks
- `infra/app.yaml`: guardrail policy, Lambda function and permissions
- `src/gate.py`, `scripts/gate-test.sh`, `scripts/corrupt_labels.py`: local release gate and failure test
- `scripts/prepare_data.py`, `scripts/choose_threshold.py`, `config/`: data mapping, release criteria, threshold analysis
- `scripts/deploy-app.sh`, `submit.sh`, `verify-inference.sh`, `collect-evidence.sh`, `cleanup.sh`
- `tests/`, `.github/workflows/ci.yml` (`tests` job) and all documents

## Data
`data/messages.csv` is derived from **Banking77** (Casanueva et al., 2020, "Efficient Intent Detection
with Dual Sentence Encoders"), published by PolyAI under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) at
https://github.com/PolyAI-LDN/task-specific-datasets. Changes: 77 intents were grouped into six teams,
12 repeated messages were removed, and both files were joined with a `split` column.
All personal details in `events/` and `tests/` are invented.

## Workshop licence
```
MIT License

Copyright (c) 2026 Ravindu Fernando

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
