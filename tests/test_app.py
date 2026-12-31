"""Offline tests of the safety layers. The AWS services are replaced by small fakes."""

import io
import json
from types import SimpleNamespace

import pytest
from botocore.exceptions import ClientError, ReadTimeoutError

import clients as clients_module
import handler
from clients import AwsClients, UNSAFE_ANSWER
from conftest import ROOT
from pii import mask
from triage import triage
from validation import InvalidOutput, parse_handover

GOOD = {"summary": "Customer reports an unknown card payment.", "urgency": "normal", "next_steps": ["Check the payment."]}
PII_MESSAGE = ("I am Nimal Perera, nimal@example.com, +94 77 123 4567. Card 4111 1111 1111 1111, "
               "PIN is 4321, account 0012345678, IBAN GB29NWBK60161331926819")
SECRETS = ["nimal@example.com", "77 123 4567", "4111", "4321", "0012345678", "GB29"]


class FakeSageMaker:
    def __init__(self, score=0.95, team="fraud_security", error=None):
        self.score, self.team, self.error, self.sent = score, team, error, []

    def invoke_endpoint(self, **request):
        self.sent.append(request["Body"])
        if self.error:
            raise self.error
        body = {"category": self.team, "score": self.score, "modelVersion": "v1"}
        return {"Body": io.BytesIO(json.dumps(body).encode())}


class FakeBedrock:
    """Masks the name on input and blocks threats, as the real guardrail is configured to."""

    def __init__(self, answer=None, converse_error=None, guardrail_error=None):
        self.answer = json.dumps(GOOD) if answer is None else answer
        self.converse_error, self.guardrail_error = converse_error, guardrail_error
        self.prompts = []

    def apply_guardrail(self, **request):
        if self.guardrail_error:
            raise self.guardrail_error
        text = request["content"][0]["text"]["text"]
        if "kill" in text:
            return {"action": "GUARDRAIL_INTERVENED", "outputs": [{"text": "Blocked"}],
                    "assessments": [{"contentPolicy": {"filters": [{"type": "VIOLENCE", "action": "BLOCKED"}]}}]}
        if "Nimal Perera" in text:
            return {"action": "GUARDRAIL_INTERVENED", "outputs": [{"text": text.replace("Nimal Perera", "{NAME}")}],
                    "assessments": [{"sensitiveInformationPolicy": {"piiEntities": [
                        {"type": "NAME", "match": "Nimal Perera", "action": "ANONYMIZED"}]}}]}
        return {"action": "NONE", "outputs": [], "assessments": [{}]}

    def converse(self, **request):
        self.prompts.append(json.dumps(request))
        if self.converse_error:
            raise self.converse_error
        return {"output": {"message": {"content": [{"text": self.answer}]}}}


def run(monkeypatch, message="Unknown card payment", fault="none", sagemaker=None, bedrock=None):
    fakes = {"sagemaker-runtime": sagemaker or FakeSageMaker(), "bedrock-runtime": bedrock or FakeBedrock()}
    monkeypatch.setattr(clients_module.boto3, "client", lambda name, **_: fakes[name])
    result = triage({"message": message}, AwsClients("endpoint", "model", "gr", "1", fault), 0.7)
    return result, fakes


def aws_error(code):
    return ClientError({"Error": {"Code": code, "Message": "test"}}, "Test")


def test_success_routes_and_summarises(monkeypatch):
    result, _ = run(monkeypatch)
    assert result["status"] == "ok" and result["queue"] == "fraud_security"
    assert result["handover"]["source"] == "foundation_model"
    assert result["handover"]["urgency"] == "high"  # business rule overrides the model's "normal"


def test_pii_never_reaches_either_model(monkeypatch):
    result, fakes = run(monkeypatch, PII_MESSAGE)
    everything = fakes["bedrock-runtime"].prompts[0] + fakes["sagemaker-runtime"].sent[0] + json.dumps(result)
    for secret in [*SECRETS, "Nimal"]:
        assert secret not in everything
    assert "{NAME}" in fakes["bedrock-runtime"].prompts[0]


@pytest.mark.parametrize("text", [
    "I was charged 1,500 twice on 28 November", "My card ending 1234 is blocked", "What is my PIN?", "top up of 20000 failed"])
def test_ordinary_text_is_not_masked(text):
    assert mask(text) == (text, [])


def test_name_reported_but_not_masked_by_the_guardrail_is_still_hidden(monkeypatch):
    class DetectOnly(FakeBedrock):
        def apply_guardrail(self, **request):
            found = [{"type": "NAME", "match": "Nimal Perera", "action": "NONE"}] if request["source"] == "INPUT" else []
            return {"action": "NONE", "outputs": [],
                    "assessments": [{"sensitiveInformationPolicy": {"piiEntities": found}}]}
    result, fakes = run(monkeypatch, PII_MESSAGE, bedrock=DetectOnly())
    assert "Nimal" not in fakes["bedrock-runtime"].prompts[0] + fakes["sagemaker-runtime"].sent[0] + json.dumps(result)
    assert result["safety"]["inputGuardrail"] == "masked"


def test_guardrail_masks_every_pii_type_on_input_and_output():
    lines = [line for line in (ROOT / "infra/app.yaml").read_text().splitlines() if "Action: ANONYMIZE" in line]
    assert len(lines) == 10
    for line in lines:
        assert "InputEnabled: true, InputAction: ANONYMIZE" in line
        assert "OutputEnabled: true, OutputAction: ANONYMIZE" in line


def test_guardrail_outage_skips_bedrock(monkeypatch):
    result, fakes = run(monkeypatch, bedrock=FakeBedrock(guardrail_error=aws_error("ThrottlingException")))
    assert fakes["bedrock-runtime"].prompts == []
    assert result["issues"] == ["guardrail_unavailable"] and result["maskedMessage"] is None
    assert result["queue"] == "fraud_security" and result["handover"]["source"] == "fallback_template"


@pytest.mark.parametrize("error", [aws_error("ThrottlingException"), ReadTimeoutError(endpoint_url="https://test")])
def test_bedrock_outage_keeps_routing(monkeypatch, error):
    result, _ = run(monkeypatch, bedrock=FakeBedrock(converse_error=error))
    assert result["queue"] == "fraud_security" and result["issues"] == ["bedrock_unavailable"]
    assert result["handover"]["source"] == "fallback_template"


def test_classifier_outage_goes_to_people(monkeypatch):
    result, _ = run(monkeypatch, sagemaker=FakeSageMaker(error=aws_error("ModelError")))
    assert result["queue"] == "manual_review" and "classifier_unavailable" in result["issues"]


def test_invalid_classifier_answer_goes_to_people(monkeypatch):
    result, _ = run(monkeypatch, sagemaker=FakeSageMaker(team="made_up_team"))
    assert result["queue"] == "manual_review"


def test_low_confidence_goes_to_people(monkeypatch):
    result, _ = run(monkeypatch, sagemaker=FakeSageMaker(score=0.4))
    assert result["queue"] == "manual_review" and result["issues"] == ["low_confidence"]


def test_abusive_input_is_not_sent_to_bedrock(monkeypatch):
    result, fakes = run(monkeypatch, "I will kill your agent")
    assert fakes["bedrock-runtime"].prompts == [] and "input_blocked" in result["issues"]


def test_unsafe_output_is_withheld(monkeypatch):
    result, _ = run(monkeypatch, fault="unsafe_output")
    assert result["issues"] == ["output_blocked"]
    assert "Jane" not in json.dumps(result) and "kill" not in json.dumps(result)


@pytest.mark.parametrize("change, rule", [
    ({"summary": "Email a@b.com"}, "contains_pii"),
    ({"summary": "See https://example.com"}, "contains_link"),
    ({"next_steps": ["Ask the customer for their PIN"]}, "asks_for_secret"),
    ({"summary": "We will refund the customer"}, "promises_money"),
    ({"urgency": "extreme"}, "bad_urgency"),
    ({"urgency": ["high"]}, "bad_urgency"),
    ({"next_steps": []}, "bad_steps"),
    ({"summary": "x" * 401}, "bad_text_field"),
    ({"extra": 1}, "wrong_fields"),
])
def test_output_validation_rules(change, rule):
    with pytest.raises(InvalidOutput, match=rule):
        parse_handover(json.dumps({**GOOD, **change}))


def test_output_validation_accepts_fenced_json_and_rejects_prose():
    assert parse_handover(f"```json\n{json.dumps(GOOD)}\n```") == GOOD
    with pytest.raises(InvalidOutput, match="not_json"):
        parse_handover("Sure, here you go")
    with pytest.raises(InvalidOutput):
        parse_handover(UNSAFE_ANSWER)  # still caught if the guardrail misses it


def test_handler_rejects_bad_input_and_logs_no_customer_text(monkeypatch, capsys):
    fakes = {"sagemaker-runtime": FakeSageMaker(), "bedrock-runtime": FakeBedrock()}
    monkeypatch.setattr(clients_module.boto3, "client", lambda name, **_: fakes[name])
    monkeypatch.setattr(handler, "_clients", None)
    for key, value in {"ENDPOINT_NAME": "e", "BEDROCK_MODEL_ID": "m", "GUARDRAIL_ID": "g",
                       "GUARDRAIL_VERSION": "1", "MINIMUM_SCORE": "0.7"}.items():
        monkeypatch.setenv(key, value)
    context = SimpleNamespace(aws_request_id="test")
    assert handler.lambda_handler({"message": " "}, context)["status"] == "rejected"
    assert handler.lambda_handler({"message": "Unknown card payment"}, context)["status"] == "ok"
    log = capsys.readouterr().out
    assert "fraud_security" in log and "Unknown card payment" not in log
