"""Apply the release criteria to an evaluation report, as the cloud pipeline does.

Exit code 0 means the candidate may be registered; 3 means it is rejected.
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def failed_criteria(report, minimums):
    metrics = report["multiclass_classification_metrics"]
    return [
        f"{name} = {metrics[name]['value']:.3f}, minimum {minimum:.2f}"
        for name, minimum in minimums.items()
        if not metrics[name]["value"] >= minimum
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--criteria", type=Path, default=ROOT / "config/release_criteria.json")
    args = parser.parse_args()

    report = json.loads(args.report.read_text(encoding="utf-8"))
    minimums = json.loads(args.criteria.read_text(encoding="utf-8"))["minimums"]
    failures = failed_criteria(report, minimums)
    print(f"Candidate {report['modelVersion']}: {'REJECTED, not registered' if failures else 'PASSED, may be registered'}")
    for failure in failures:
        print(f"  FAILED {failure}")
    raise SystemExit(3 if failures else 0)


if __name__ == "__main__":
    main()
