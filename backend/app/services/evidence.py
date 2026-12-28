"""Small, inspectable checks. No remote calls or domain-specific vocabulary."""
import re
from difflib import get_close_matches

STRONG = -3.948604077100754
RESCUE = -5.0
SIMILAR = 0.50
STOP = set("""i me my can could would should will the a an how what which when where why who
    are is was were for about in on do does did many much it they these those get have has
    to from tell of with and or that this there be please give explain show after before
    must required request requests""".split())
MONTH = re.compile(r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b", re.I)


def terms(text):
    return {word.rstrip("s") for word in re.findall(r"\w+", text.lower())
            if len(word) > 1 and word not in STOP}


def correct_typo(question, candidates):
    """Return a one-word spelling correction while preserving the question."""
    vocab = set(re.findall(r"\w+", " ".join(c["text"] for c in candidates).lower()))
    for word in re.findall(r"\b[a-z]{5,}\b", question.lower()):
        if word not in vocab:
            matches = get_close_matches(word, sorted(vocab), n=1, cutoff=0.84)
            if matches:
                return re.sub(rf"\b{word}\b", matches[0], question, flags=re.I)
    return question


def relevant(question, row):
    score = row["rerank_score"]
    if score >= STRONG:
        return True
    if row.get("cosine", 0) < SIMILAR:
        return False
    words = terms(question)
    return score >= RESCUE or bool(words and words <= terms(row["text"]))
