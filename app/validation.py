"""Validate foundation model output before anyone sees it or any system uses it."""

import json
import re

from pii import mask

URGENCIES = {"low", "normal", "high"}
KEYS = {"summary", "urgency", "next_steps"}
URL = re.compile(r"(?i)https?://|www\.")
# Staff must never be told to collect secrets, and the model must not promise money.
ASKS_FOR_SECRET = re.compile(
    r"(?i)\b(?:ask|request|collect|obtain)\b[^.]{0,40}\b(?:pin|password|passcode|cvv|cvc|otp|full card number)\b")
PROMISES_MONEY = re.compile(
    r"(?i)\b(?:we|bank|you)\s+will\s+(?:be\s+)?(?:refund|compensat|reimburs)|\bguarantee[ds]?\b")


class InvalidOutput(Exception):
    """The model answer broke the contract. The message holds a rule name, never text."""


def _text(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise InvalidOutput("bad_text_field")
    return value.strip()


def parse_handover(raw):
    raw = raw.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", raw, re.DOTALL)
    try:
        data = json.loads(fenced.group(1) if fenced else raw)
    except (ValueError, RecursionError):
        raise InvalidOutput("not_json") from None
    if not isinstance(data, dict) or set(data) != KEYS:
        raise InvalidOutput("wrong_fields")
    if not isinstance(data["urgency"], str) or data["urgency"] not in URGENCIES:
        raise InvalidOutput("bad_urgency")
    steps = data["next_steps"]
    if not isinstance(steps, list) or not 1 <= len(steps) <= 3:
        raise InvalidOutput("bad_steps")

    handover = {
        "summary": _text(data["summary"], 400),
        "urgency": data["urgency"],
        "next_steps": [_text(step, 200) for step in steps],
    }
    for text in [handover["summary"], *handover["next_steps"]]:
        if mask(text)[1]:
            raise InvalidOutput("contains_pii")
        if URL.search(text):
            raise InvalidOutput("contains_link")
        if ASKS_FOR_SECRET.search(text):
            raise InvalidOutput("asks_for_secret")
        if PROMISES_MONEY.search(text):
            raise InvalidOutput("promises_money")
    return handover
