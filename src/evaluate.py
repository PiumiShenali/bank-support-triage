"""Score a model archive on the held-out test split. Adapted from the workshop repo."""

import argparse
import json
import tarfile
from pathlib import Path

import joblib
from sklearn.metrics import classification_report

from dataset import load_split

CRITICAL_TEAM = "fraud_security"


def archive_member(archive, name):
    for member in archive.getmembers():
        if member.isfile() and member.name.removeprefix("./") == name:
            return archive.extractfile(member)
    raise ValueError(f"Missing {name} in model archive")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    # joblib can execute code, so only archives from our own private bucket are loaded.
    with tarfile.open(args.model, "r:gz") as archive:
        with archive_member(archive, "message_router.joblib") as model_file:
            model = joblib.load(model_file)
        with archive_member(archive, "model-version.txt") as version_file:
            version = version_file.read().decode().strip()

    texts, labels = load_split(args.data, "test")
    report = classification_report(labels, model.predict(texts), output_dict=True, zero_division=0)
    recalls = {team: report[team]["recall"] for team in sorted(set(labels))}
    result = {
        "modelVersion": version,
        "test_count": len(labels),
        "recall_by_team": recalls,
        "multiclass_classification_metrics": {
            "accuracy": {"value": report["accuracy"]},
            "macro_f1": {"value": report["macro avg"]["f1-score"]},
            "fraud_security_recall": {"value": recalls[CRITICAL_TEAM]},
            "lowest_team_recall": {"value": min(recalls.values())},
        },
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
