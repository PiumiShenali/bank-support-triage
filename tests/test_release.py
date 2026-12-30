import json
import os
import subprocess
import sys
import tarfile

import pytest

from clients import TEAMS
from conftest import ROOT
from gate import failed_criteria

MINIMUMS = json.loads((ROOT / "config/release_criteria.json").read_text())["minimums"]


def report(value):
    return {"multiclass_classification_metrics": {name: {"value": value} for name in MINIMUMS}}


def test_gate_passes_at_threshold_and_fails_below():
    assert failed_criteria(report(0.90), {name: 0.90 for name in MINIMUMS}) == []
    assert len(failed_criteria(report(0.50), MINIMUMS)) == len(MINIMUMS)


def test_gate_fails_on_not_a_number():
    assert len(failed_criteria(report(float("nan")), MINIMUMS)) == len(MINIMUMS)


@pytest.mark.parametrize("mode", ["processing", "training"])
def test_cloud_pipeline_uses_the_same_criteria_and_registers_only_on_success(mode):
    arguments = ["bucket", "s3://bucket/data", "train", "serve", "role", "group", "v1", "ml.a", "ml.b", "ml.c", mode]
    output = subprocess.run([sys.executable, ROOT / "scripts/pipeline-definition.py", *arguments],
                            check=True, capture_output=True, text=True).stdout
    definition = json.loads(output)
    assert sorted(p["DefaultValue"] for p in definition["Parameters"]) == sorted(MINIMUMS.values())
    gate = definition["Steps"][-1]
    paths = [c["LeftValue"]["Std:JsonGet"]["Path"] for c in gate["Arguments"]["Conditions"]]
    assert paths == [f"multiclass_classification_metrics.{name}.value" for name in MINIMUMS]
    assert [s["Type"] for s in gate["Arguments"]["IfSteps"]] == ["RegisterModel"]
    assert [s["Type"] for s in gate["Arguments"]["ElseSteps"]] == ["Fail"]
    assert "RegisterModel" not in [s["Type"] for s in definition["Steps"]]
    assert gate["Arguments"]["IfSteps"][0]["Arguments"]["ModelApprovalStatus"] == "PendingManualApproval"


def test_training_code_builds_the_archive_for_a_processing_job(tmp_path):
    data = tmp_path / "messages.csv"
    data.write_text("text,label,split\ncard stolen,fraud_security,train\ncard late,cards,train\n")
    archive = tmp_path / "model.tar.gz"
    subprocess.run([sys.executable, ROOT / "src/train.py"], check=True, env={
        **os.environ, "TRIAGE_DATA_PATH": str(data), "TRIAGE_MODEL_DIR": str(tmp_path / "model"),
        "TRIAGE_MODEL_VERSION": "test", "TRIAGE_ARCHIVE_PATH": str(archive)})
    with tarfile.open(archive) as contents:
        assert sorted(contents.getnames()) == ["message_router.joblib", "model-version.txt"]


def test_app_teams_match_the_training_labels():
    assert TEAMS == set(json.loads((ROOT / "config/intent_to_team.json").read_text()))
