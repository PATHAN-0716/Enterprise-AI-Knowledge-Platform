"""Small, inspectable checks. No remote calls or domain-specific vocabulary."""
import operator
import re
from decimal import Decimal, DecimalException
from difflib import get_close_matches

STRONG = -3.948604077100754
RESCUE = -5.0
SIMILAR = 0.50
STOP = set("""i me my can could would should will the a an how what which when where why who
    are is was were for about in on do does did many much it they these those get have has
    to from tell of with and or that this there be please give explain show after before
    must required request requests""".split())
MONTH = re.compile(r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b", re.I)
NUMBER = r"\d+(?:\.\d+)?"
EQUATION = re.compile(rf"({NUMBER})\s*([+*/-])\s*({NUMBER})\s*=\s*({NUMBER})")
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}


def terms(text):
    return {word.rstrip("s") for word in re.findall(r"\w+", text.lower())
            if len(word) > 1 and word not in STOP}


def retry_query(question, candidates):
    """Correct at most one likely typo against the local shortlist."""
    vocab = set(re.findall(r"\w+", " ".join(c["text"] for c in candidates).lower()))
    for word in re.findall(r"\b[a-z]{5,}\b", question.lower()):
        if word not in vocab:
            matches = get_close_matches(word, vocab, n=1, cutoff=0.84)
            if matches:
                return re.sub(rf"\b{word}\b", matches[0], question, flags=re.I)
    return " ".join(sorted(terms(question))) or question


def relevant(question, row):
    score = row["rerank_score"]
    if score >= STRONG:
        return True
    if row.get("cosine", 0) < SIMILAR:
        return False
    words = terms(question)
    return score >= RESCUE or bool(words and words <= terms(row["text"]))


def sufficient(question, rows):
    """Reject obvious holes even when the passage is topically similar."""
    text = "\n".join(row["text"] for row in rows)
    text = re.sub(r"(?im)^(policy|version|effective|status):.*$", "", text)
    # A frequency alone does not establish when an event occurs.
    if re.match(r"when\b", question, re.I) and not (
        MONTH.search(text) or re.search(r"\b(at|on|after|before|within|from|every|during|upon|by|until|am|pm|days?)\b|\d:\d", text, re.I)
    ):
        return False
    words = terms(question)
    shared = words & terms(text)
    if not shared and rows[0]["rerank_score"] < 0 and rows[0].get("cosine", 0) < SIMILAR:
        return False
    if re.match(r"who\b", question, re.I) and len(shared) < len(words) and not re.search(
            r"\b(by|from)\b|\b\w+(?:or|er|ist|ian)\b", text, re.I) and rows[0]["rerank_score"] < 1:
        return False
    if any(month.lower() not in text.lower() for month in MONTH.findall(question)):
        return False
    if re.search(r"\bhow (many|much|long)\b", question, re.I) and not re.search(
        r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|unlimited)\b", text, re.I
    ):
        return False
    if re.search(r"\b(total of|difference between|combined|sum of)\b", question, re.I):
        if len(re.findall(NUMBER, text)) < 2:
            return False
    # A single shared noun is weak evidence for an unmentioned attribute.
    if len(words) >= 2 and len(shared) == 1 and rows[0]["rerank_score"] < 0:
        return rows[0].get("cosine", 0) >= SIMILAR
    return True


def numbers_valid(claim, evidence, question):
    """Check operands against cited evidence and compute without evaluating model code."""
    values = set(re.findall(NUMBER, evidence))
    if "=" in claim:
        match = EQUATION.search(claim)
        if not match or len(claim) > 512:
            return False
        a, op, b, result = match.groups()
        if not ({a, b} & values) or not {a, b} <= values.union(re.findall(NUMBER, question)):
            return False
        try:
            if OPS[op](Decimal(a), Decimal(b)) != Decimal(result):
                return False
        except DecimalException:
            return False
        claim = claim[:match.start()] + claim[match.end():]
    return set(re.findall(NUMBER, claim)) <= values
