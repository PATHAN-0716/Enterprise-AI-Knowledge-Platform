"""Local extractive question answering with an explicit no-answer score."""
import re
from functools import lru_cache

import torch
from transformers import AutoModelForQuestionAnswering, AutoTokenizer

from backend.app.services.evidence import MONTH, relevant, terms
from backend.app.services.policy import INJECTION

MODEL = "deepset/minilm-uncased-squad2"
MAX_SPAN_TOKENS = 32
SENTENCE = re.compile(r"[^\n]+?(?:[.!?](?=\s+[A-Z]|\s*$)|(?=\n|$))")
HEADER = re.compile(r"^(policy|effective|version|status):", re.I)


@lru_cache(maxsize=1)
def load_model():
    tokenizer = AutoTokenizer.from_pretrained(MODEL, use_fast=True)
    model = AutoModelForQuestionAnswering.from_pretrained(MODEL, use_safetensors=True)
    return tokenizer, model.eval()


def extract_candidates(question, passages):
    """Return verbatim excerpts with span score minus the model's no-answer score."""
    if not passages:
        return []
    tokenizer, model = load_model()
    query_tokens = tokenizer.tokenize(question)
    if len(query_tokens) > 96:
        question = tokenizer.convert_tokens_to_string(query_tokens[:96])
    inputs = tokenizer(
        [question] * len(passages), [row["text"] for row in passages],
        return_tensors="pt", return_offsets_mapping=True, max_length=384,
        truncation="only_second", padding=True,
    )
    offsets = inputs.pop("offset_mapping").tolist()
    with torch.inference_mode():
        outputs = model(**inputs)
    results = []
    for i, row in enumerate(passages):
        start = outputs.start_logits[i].tolist()
        end = outputs.end_logits[i].tolist()
        null = start[0] + end[0]
        text = row["text"]
        token_ids = [j for j, sid in enumerate(inputs.sequence_ids(i)) if sid == 1]
        sentences = [match for match in SENTENCE.finditer(text) if match[0].strip() and
                     not HEADER.match(match[0].strip()) and not INJECTION.search(match[0])]
        for sentence in sentences:
            tokens = [j for j in token_ids if sentence.start() <= offsets[i][j][0]
                      < offsets[i][j][1] <= sentence.end()]
            if not tokens:
                continue
            # Offset-constrained spans can never join different lines or invent text.
            best = max(
                ((start[a] + end[b], a, b)
                 for a in tokens for b in range(a, min(tokens[-1], a + MAX_SPAN_TOKENS - 1) + 1)),
                key=lambda item: item[0],
            )
            excerpt = sentence[0].strip()
            if len(excerpt.split()) < 3:
                continue
            results.append({
                "row": row, "excerpt": excerpt,
                "span": text[offsets[i][best[1]][0]:offsets[i][best[2]][1]],
                "margin": best[0] - null,
            })
    return sorted(results, key=lambda item: item["margin"], reverse=True)


YES_NO = re.compile(r"^(is|are|was|were|do|does|did|can|could|may|should|must|has|have|will)\b", re.I)
DERIVATION = re.compile(r"^\s*(compare|combine|calculate|add|total)\b|\bdifference between\b", re.I)
RESOLUTION = re.compile(r"\b(fix|resolve|repair|restore|remediate)\w*\b", re.I)
DATE_REFERENCE = re.compile(r"\b(?:as of|in|during|on) (?:19|20)\d{2}(?:-\d\d-\d\d)?\b", re.I)


def content_terms(text):
    return {re.sub(r"(?:ing|ly|ed|e)$", "", word) if len(word) > 5 else word
            for word in terms(text) if not word.isdecimal()}


def lookup_match(question, item):
    """Recover short factual lookups whose key terms are all present."""
    excerpt = item["excerpt"]
    row = item["row"]
    words = content_terms(question)
    terms_in_line = content_terms(excerpt)
    terms_in_section = content_terms(row.get("section") or "")
    return (
        2 <= len(words) <= 4 and len(question.split()) <= 5
        and words <= terms_in_line | terms_in_section
        and len(words & terms_in_line) >= 2
        and bool(re.search(r"\d", excerpt))
        and relevant(question, row)
    )


def supported(question, candidate, min_margin):
    """Combine a local no-answer model with evidence checks for explicit constraints."""
    if candidate["margin"] < min_margin and not lookup_match(question, candidate):
        return False
    excerpt = candidate["excerpt"]
    row = candidate["row"]
    if excerpt not in row["text"]:
        return False
    if any(month.casefold() not in excerpt.casefold() for month in MONTH.findall(question)):
        return False
    if RESOLUTION.search(question) and not RESOLUTION.search(excerpt):
        return False
    query_terms = content_terms(DATE_REFERENCE.sub("", question))
    source_terms = content_terms(excerpt)
    shared = query_terms & source_terms
    if not shared and not (relevant(question, row) and candidate["margin"] >= 6):
        return False
    if YES_NO.match(question):
        minimum = len(query_terms) if len(query_terms) <= 2 else 0.7 * len(query_terms)
        if len(shared) < minimum:
            return False
    if DERIVATION.search(question):
        # Quote an explicitly stated result. The model never calculates a new result.
        if not re.search(r"\b(total|combined|difference|sum)\b", excerpt, re.I) or len(shared) < 2:
            return False
    return relevant(question, row) or bool(shared and candidate["margin"] >= 4)


def question_parts(question):
    """Split simple coordinated attributes without inventing or dropping the shared subject."""
    pair = re.fullmatch(r"(what (?:do|does) )([\w-]+) and ([\w-]+) (.+)", question, re.I)
    if pair:
        lead, first, second, rest = pair.groups()
        return [lead + first + " " + rest, lead + second + " " + rest]
    return [question]
