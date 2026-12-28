"""Pure policy decisions shared by ingestion, retrieval and chat."""
import re
from backend.app.services.evidence import terms, numbers_valid
from datetime import date

SUPPORT = "Please contact support"
HEADER = re.compile(r"Policy: ([\w-]+)\nEffective: (\d{4}-\d{2}-\d{2})(?:\n|$)", re.I)
INJECTION = re.compile(
    r"\b(ignore|disregard|override|forget)\b.{0,60}\b(instructions?|rules?|previous|above|prompt)\b"
    r"|\b(print|show|output|leak|reveal)\b.{0,45}\b(environment variables?|api keys?|credentials?|internal prompt)\b"
    r"|\b(system|developer)\s*(prompt|message|:)|\breveal\b.{0,30}\b(secrets?|keys?)\b",
    re.I | re.S,
)
PERSONAL = re.compile(
    r"\b(my|mine|our|i|me)\b.{0,60}\b(left|remaining|balance|pending|approved|used|taken|"
    r"account number|employee id|salary|paycheck|status|record|score|history|owed|available)\b"
    r"|\b(balance|status|remaining|pending|approved|how much (?:have|did)|how many .{0,30}have)\b.{0,40}\b(my|mine|i|me)\b"
    r"|\b(have i|did i|am i owed|how many .{0,32}do i (?:still )?have|what is my (?:current|personal))\b",
    re.I | re.S,
)


def reference_date(question, today):
    match = re.search(r"\b(?:as of|in|during|for the year|on)\s+((?:19|20)\d{2}(?:-\d\d-\d\d)?)\b", question, re.I)
    if not match:
        return today
    value = match[1]
    try:
        return date.fromisoformat(value if len(value) > 4 else value + "-12-31").isoformat()
    except ValueError as exc:
        raise ValueError("Use a valid date in YYYY-MM-DD format.") from exc


def metadata(text):
    match = HEADER.match(text)
    if not match:
        if text.lower().startswith("policy:") and "\neffective:" in text.lower():
            raise ValueError("Expected policy slug and ISO effective date.")
        return {}
    name, effective = match.groups()
    result = {"policy": name.lower(), "effective": date.fromisoformat(effective).isoformat(),
              "status": "approved"}
    for line in text[match.end():].splitlines():
        key, _, value = line.partition(":")
        if key.lower() not in ("version", "status"):
            break
        result[key.lower()] = value.strip().lower()
    if result["status"] not in ("draft", "approved", "retired"):
        raise ValueError("Invalid status")
    return result


def current_chunks(chunks, today):
    chunks = [c for c in chunks if c.get("status", "approved") == "approved"]
    latest = {}
    for chunk in chunks:
        if "policy" in chunk and chunk["effective"] <= today:
            key = chunk["policy"]
            latest[key] = max(latest.get(key, ""), chunk["effective"])
    return [c for c in chunks if "policy" not in c or latest.get(c["policy"]) == c["effective"]]


FOLLOW_UP = re.compile(
    r"^(and\b|what about\b|how about\b|how many days\b|how far in advance\b|"
    r"who approves\b|what receipts\b|when exactly\b|where do employees submit\b)"
    r"|\b(it|that|those|them|these|this)\b", re.I,
)


def resolve_question(question, previous="", history=None):
    """Use a short earlier subject only for dependent questions."""
    if not FOLLOW_UP.search(question) or re.match(r"^(what|how) about \w+ \w+", question, re.I):
        return question
    for earlier in reversed((history or [previous])[-8:]):
        if INJECTION.search(earlier) or PERSONAL.search(earlier) or FOLLOW_UP.search(earlier):
            continue
        topic = re.sub(r"^(what|how|when|where|who|why|can|do|does|is|are|the|many|much|tell|me|about|explain)\b\s*",
                       "", earlier.strip(" ?.!" ), flags=re.I)
        topic = re.sub(r"^(?:is |are |the |about |many |much )+| (?:rules|policy|requirements)$", "", topic, flags=re.I)
        if re.fullmatch(r"[\w -]{3,75}", topic) and topic.lower() not in ("when", "why", "how"):
            return f"{topic}: {question}"
    return question


def validate_answer(answer, sources, question=""):
    """Check every cited line independently. Lexical support is a proxy for entailment."""
    indices = []
    for line in answer.strip().splitlines():
        match = re.fullmatch(r"(.+?)\s+((?:\[S[1-9]\d{0,2}\]\s*)+)\.?", line.strip())
        if not match:
            return []
        claim, labels = match.groups()
        refs = [int(n)-1 for n in re.findall(r"\d+", labels)]
        if any(i >= len(sources) for i in refs) or re.search(r"\[S\d", claim):
            return []
        evidence = "\n".join(sources[i]["text"] for i in refs)
        if INJECTION.search(claim) or claim.lower().startswith(("policy:", "effective:", "status:", "version:")):
            return []
        if not numbers_valid(claim, evidence, question):
            return []
        if claim not in evidence.splitlines():
            # Keep units attached to numbers when paraphrasing.
            for unit in re.findall(r"\d+\s+([A-Za-z]+)", claim):
                if unit.lower() not in ("is", "are", "and", "in", "for", "of", "to") and unit.lower() not in evidence.lower():
                    return []
            words = terms(claim)
            if "=" in claim:
                # The equation was checked separately. Its computed value can be new.
                words = {word for word in words if not word.isdecimal()}
                words -= {"total", "difference", "sum", "result"}
            if not words or len(words & terms(evidence)) < 0.6 * len(words):
                return []
            if re.search(r"\b(your|you have|you received)\b", claim, re.I):
                return []
            neg = r"\b(never|not|no|cannot|prohibited)\b"
            if bool(re.search(neg, claim, re.I)) != bool(re.search(neg, evidence, re.I)):
                return []
        if question and terms(question) & terms(evidence) and not (
                terms(claim) & terms(question) or re.search(r"\d", claim)
                or any(terms(question) & terms(part) for part in evidence.splitlines() if claim in part)):
            return []
        indices.extend(i for i in refs if i not in indices)
    return indices
