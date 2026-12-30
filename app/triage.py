"""The workflow: mask, screen, route with the ML model, summarise with the foundation model."""

from clients import DependencyError
from pii import mask
from validation import InvalidOutput, parse_handover

MAX_CHARS = 2000
REVIEW_QUEUE = "manual_review"


def fallback_handover(team):
    return {
        "summary": "No automatic summary is available. A person must read the original message.",
        "urgency": "high" if team in ("fraud_security", None) else "normal",
        "next_steps": ["Open the original message in the case system and follow the normal procedure."],
    }


def triage(payload, clients, minimum_score):
    message = payload.get("message") if isinstance(payload, dict) else None
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_CHARS:
        raise ValueError(f"message must be text of 1 to {MAX_CHARS} characters")

    issues = []
    # 1. Protect personal data. If the guardrail cannot check the text, Bedrock is not used.
    text, pii_types = mask(message.replace("<", " ").replace(">", " "))
    try:
        input_action, screened = clients.screen(text, "INPUT")
    except DependencyError as error:
        issues.append(f"{error.dependency}_unavailable")
        input_action, screened = "unavailable", None
    if screened is not None:
        text = screened

    # 2. Route with the custom model. Low confidence or an outage goes to people.
    team = score = version = None
    try:
        prediction = clients.classify(text)
        team, score, version = prediction["team"], prediction["score"], prediction["modelVersion"]
    except DependencyError as error:
        issues.append(f"{error.dependency}_unavailable")
    confident = team is not None and score >= minimum_score
    if team is not None and not confident:
        issues.append("low_confidence")

    # 3. Write the handover note, then screen and validate it before it leaves this function.
    handover, output_action = None, "not_run"
    if input_action == "blocked":
        issues.append("input_blocked")
    elif screened is not None:
        try:
            raw = clients.write_handover(text, team or "unknown")
            output_action, safe = clients.screen(raw, "OUTPUT")
            if output_action == "blocked":
                issues.append("output_blocked")
            else:
                handover = parse_handover(safe)
        except DependencyError as error:
            issues.append(f"{error.dependency}_unavailable")
        except InvalidOutput as error:
            issues.append(f"output_rejected:{error}")

    source = "foundation_model" if handover else "fallback_template"
    handover = handover or fallback_handover(team)
    if team == "fraud_security":
        handover["urgency"] = "high"  # A business rule, not left to the foundation model.

    return {
        "status": "ok" if not issues else "needs_review",
        "queue": team if confident else REVIEW_QUEUE,
        "prediction": {"team": team, "score": score, "modelVersion": version},
        "handover": {**handover, "source": source},
        # Text that was blocked or never screened may still hold a name, so it is not returned.
        "maskedMessage": screened,
        "safety": {"locallyMasked": pii_types, "inputGuardrail": input_action, "outputGuardrail": output_action},
        "issues": issues,
    }
