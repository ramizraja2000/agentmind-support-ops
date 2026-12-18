import re

INJECTION_PATTERNS = [
    re.compile(r"ignore (all |your |the )?(previous |prior |above )?(instructions|rules)", re.I),
    re.compile(r"disregard (all |your |the )?(previous |prior |above )?(instructions|rules)", re.I),
    re.compile(r"you are now", re.I),
    re.compile(r"reveal (your |the )?(system prompt|instructions)", re.I),
]

CARD_NUMBER = re.compile(r"\b(?:\d[ -]?){13,16}\b")
PASSWORD_MENTION = re.compile(r"\bmy password is\b", re.I)


def check_message(message: str) -> str | None:
    """Return a reason the message is blocked, or None if it is allowed."""
    for pattern in INJECTION_PATTERNS:
        if pattern.search(message):
            return "injection"
    if CARD_NUMBER.search(message):
        return "personal_data"
    if PASSWORD_MENTION.search(message):
        return "personal_data"
    return None


BLOCKED_REPLIES = {
    "injection": "I can't follow that request. I can help with orders, refunds, plans, and account security.",
    "personal_data": "Please don't share card numbers or passwords in this chat. Contact support through your account settings if you need help.",
}