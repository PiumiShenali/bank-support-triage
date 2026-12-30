import json
import subprocess
import sys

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


def test_cloud_pipeline_uses_the_same_criteria_and_registers_only_on_success():
    arguments = ["bucket", "s3://bucket/data", "train", "serve", "role", "group", "v1", "ml.a", "ml.b", "ml.c"]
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


def test_app_teams_match_the_training_labels():
    assert TEAMS == set(json.loads((ROOT / "config/intent_to_team.json").read_text()))
