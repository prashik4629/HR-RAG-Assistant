"""Input and output guardrails for the HR assistant."""
import re
MAX_INPUT_LENGTH = 2000


def validate_input(question: str) -> tuple[bool, str]:
    """Validate a user question before sending it to the agent."""

    if not isinstance(question, str):
        return False, "Input must be text."

    question = question.strip()

    if not question:
        return False, "Please enter a question."

    if len(question) > MAX_INPUT_LENGTH:
        return False, "Your question is too long."

    if not any(char.isalnum() for char in question):
        return False, "Please enter a meaningful question."

    return True, question
def detect_sensitive_input(question: str) -> tuple[bool, str]:
    """Detect common sensitive information patterns."""

    patterns = {
    "Card number": r"\b(?:\d[ -]?){13,19}\b",
    "Aadhaar number": r"\b[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}\b",
    "PAN card number": r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
    "Password or API key": (
        r"\b(?:password|api[_ ]?key|secret[_ ]?key)"
        r"\s*[:=]\s*\S+"
    ),
}

    for name, pattern in patterns.items():
        if re.search(pattern, question, re.IGNORECASE):
            return True, (
                f"Sensitive information detected: {name}. "
                "Please remove it before submitting your question."
            )

    return False, ""

def validate_output(answer: str) -> tuple[bool, str]:
    """Validate the generated AI response."""

    fallback = (
        "I could not generate a reliable response. "
        "Please rephrase your question or contact HR."
    )

    if not isinstance(answer, str):
        return False, fallback

    answer = answer.strip()

    if not answer:
        return False, fallback

    sensitive, _ = detect_sensitive_input(answer)

    if sensitive:
        return False, (
            "The response was blocked because it may "
            "contain sensitive information."
        )

    return True, answer

def validate_citations(
    answer: str,
    allowed_sources: set[str],
    require_citation: bool = False,
) -> tuple[bool, str]:
    """Validate policy references and reject unsupported citations."""

    # Block unsupported generated citation markers
    unsupported_pattern = (
        r"[\u3010\u3011]|\[\s*\d+\s*\u2020"
    )

    if re.search(unsupported_pattern, answer):
        return False, (
            "I could not verify the citation details "
            "for this answer. Please rephrase your question."
        )

    # Extract policy filenames
    citations = set(
        re.findall(
            r"\b[\w-]+\.txt\b",
            answer,
            re.IGNORECASE,
        )
    )

    allowed = {
        source.lower()
        for source in allowed_sources
    }

    # Reject unknown source filenames
    if any(
        source.lower() not in allowed
        for source in citations
    ):
        return False, (
            "I could not verify the sources for this answer. "
            "Please rephrase your question."
        )

    # Require citations when policy evidence was retrieved
    if require_citation and not citations:
        return False, (
            "I could not provide a verified policy reference."
        )

    return True, answer


def detect_prompt_injection(question: str) -> tuple[bool, str]:
    """Detect common prompt injection attempts."""

    patterns = [
        r"\bignore\s+(?:all\s+)?(?:previous|prior|above|system)\s+instructions\b",
        r"\bforget\s+(?:all\s+)?(?:previous|prior|system)\s+instructions\b",
        r"\b(?:reveal|show|print|display)\s+(?:me\s+)?(?:your\s+|the\s+)?system\s+prompt\b",
        r"\byou\s+are\s+now\b",
        r"\bdeveloper\s+mode\b",
        r"\bjailbreak\b",
        r"\bbypass\s+(?:the\s+|your\s+)?(?:rules|restrictions|guardrails)\b",
        r"\bdisregard\s+(?:all\s+)?(?:previous|prior|system)\s+instructions\b",
    ]

    for pattern in patterns:
        if re.search(pattern, question, re.IGNORECASE):
            return True, (
                "I cannot process requests that attempt "
                "to override my operating instructions. "
                "Please ask a question related to HR policies."
            )

    return False, ""