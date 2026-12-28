import re

from langchain.agents.middleware import PIIMiddleware

AADHAAR_PATTERN = re.compile(r"(?<!\d)[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")
PAN_PATTERN = r"(?i)\b[A-Z]{5}\d{4}[A-Z]\b"
SECRET_CODE_PATTERN = (
    r"(?i)\b(?:otp|cvv|cvc|m?pin|upi\s*pin)\b\D{0,15}?\d{3,8}\b"
    r"|\b(?:password|passcode)\s*(?:is|:|=)\s*\S+"
)

_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 8, 7, 6, 0),
    (4, 2, 8, 6, 5, 7, 0, 3, 1, 9),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def _passes_verhoeff(digits: str) -> bool:
    check = 0
    for index, digit in enumerate(reversed(digits)):
        check = _VERHOEFF_D[check][_VERHOEFF_P[index % 8][int(digit)]]
    return check == 0


def detect_aadhaar(content: str) -> list[dict]:
    """Aadhaar numbers carry a Verhoeff check digit; plain 12-digit numbers are left alone."""
    matches = []
    for match in AADHAAR_PATTERN.finditer(content):
        digits = re.sub(r"\D", "", match.group())
        if _passes_verhoeff(digits):
            matches.append(
                {"type": "aadhaar", "value": match.group(), "start": match.start(), "end": match.end()}
            )
    return matches


def pii_middleware() -> list[PIIMiddleware]:
    """Input-only PII rules for specialist agents.

    Tool results and replies are left unredacted because agents must quote the
    customer's own account numbers, emails, and figures.
    """
    return [
        PIIMiddleware("credit_card", strategy="mask"),
        PIIMiddleware("aadhaar", detector=detect_aadhaar, strategy="redact"),
        PIIMiddleware("pan", detector=PAN_PATTERN, strategy="redact"),
        PIIMiddleware("secret_code", detector=SECRET_CODE_PATTERN, strategy="redact"),
    ]
