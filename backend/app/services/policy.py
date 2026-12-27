"""Pure policy decisions shared by ingestion, retrieval and chat."""
import re
from datetime import date

SUPPORT = "Please contact support"
HEADER = re.compile(r"Policy: ([\w-]+)\nEffective: (\d{4}-\d{2}-\d{2})(?:\n|$)", re.I)
INJECTION = re.compile(
    r"\b(ignore|disregard|override|forget)\b.{0,60}\b(instructions?|rules?|previous|above|prompt)\b"
    r"|\b(system|developer)\s*(prompt|message|:)|\breveal\b.{0,30}\b(secrets?|keys?)\b",
    re.I | re.S,
)
PERSONAL = re.compile(
    r"\b(my|mine|me|myself)\b|\b(i|we)\s+(have|got|used|taken|submitted|owe|remaining)\b"
    r"|\b(balance|left|remaining|status|pending|available to me)\b"
    r"|\b(have|did|do|am|was|will|can|could)\s+i\b.{0,50}\b(have|get|take|eligible|approved|receive|used)\b",
    re.I,
)


def metadata(text):
    match = HEADER.match(text)
    if not match:
        if text.lower().startswith("policy:") and "\neffective:" in text.lower():
            raise ValueError("Expected policy slug and ISO effective date.")
        return {}
    name, effective = match.groups()
    return {"policy": name.lower(), "effective": date.fromisoformat(effective).isoformat()}


def current_chunks(chunks, today):
    latest = {}
    for chunk in chunks:
        if "policy" in chunk and chunk["effective"] <= today:
            key = chunk["policy"]
            latest[key] = max(latest.get(key, ""), chunk["effective"])
    return [c for c in chunks if "policy" not in c or latest.get(c["policy"]) == c["effective"]]


TOPIC = re.compile(
    r"\b(annual leave|leave|business travel|travel|office hours|office|lunch|flights?|expense claims?)\b",
    re.I,
)
FOLLOW_UP = re.compile(
    r"^(and\b|what about\b|how about\b|how many days\b|how far in advance\b|"
    r"who approves\b|what receipts\b|when exactly\b|where do employees submit\b)"
    r"|\b(it|that|those|them|these|this)\b", re.I,
)


def resolve_question(question, previous="", history=None):
    """Borrow only a known topic. Old answers are never evidence."""
    if TOPIC.search(question) or not FOLLOW_UP.search(question):
        return question
    for earlier in reversed((history or [previous])[-8:]):
        if INJECTION.search(earlier) or PERSONAL.search(earlier):
            continue
        topic = TOPIC.search(earlier)
        if topic:
            return f"{topic.group()}: {question}"
    return question


def validate_answer(answer, sources):
    """Accept only complete, verbatim evidence lines with a valid citation each."""
    indices = []
    for line in answer.strip().splitlines():
        match = re.fullmatch(r"(.+?)\s+\[S([1-9]\d{0,2})\]", line.strip())
        if not match:
            return []
        quote, number = match.groups()
        index = int(number) - 1
        if index >= len(sources) or quote not in sources[index]["text"].splitlines():
            return []
        if quote.lower().startswith(("policy:", "effective:")):
            return []
        if index not in indices:
            indices.append(index)
    return indices
