"""First PII layer: deterministic masking inside our own code, before any AI call.

Names and addresses have no fixed pattern, so the Bedrock guardrail handles those
in the second layer (see clients.screen).
"""

import re

PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b")),
    ("CARD_NUMBER", re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)")),
    ("SECRET", re.compile(
        r"(?i)\b(?P<label>pin|cvv|cvc|password|passcode|otp)(?P<link>\s*(?:number|code)?\s*(?:is|was|:|=)\s*)"
        r"(?P<value>(?=\S*\d)\S*\w)")),
    ("PHONE", re.compile(r"(?<![\w])\+?\(?\d(?:[ ()-]{0,2}\d){8,14}(?!\w)")),
    ("ACCOUNT_OR_ID", re.compile(r"\b\d{6,12}[VvXx]?\b")),
]


def mask(text):
    """Return the masked text and the sorted list of PII types that were found."""
    found = set()
    for name, pattern in PATTERNS:
        def replace(match, name=name):
            found.add(name)
            if name == "SECRET":
                return f"{match['label']}{match['link']}[SECRET]"
            return f"[{name}]"
        text = pattern.sub(replace, text)
    return text, sorted(found)
