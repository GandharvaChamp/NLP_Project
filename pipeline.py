"""
pipeline.py

Hindi-English Support Ticket Router — End-to-End Pipeline

Chains together every stage built across Weeks 1-4:
  1. Language identification (Week 1)
  2. Normalization + custom tokenization (Week 2)
  3. Named entity recognition (Week 3, MuRIL)
  4. Intent classification (Week 4, MuRIL)
  5. Urgency classification (Week 4, MuRIL)
  6. Confidence-based routing (Week 5)

Usage:
    from pipeline import process_ticket

    result = process_ticket("mera loan abhi tak approve nahi hua, urgent chahiye reply")
    print(result)

Expects the following files/folders to exist relative to the working directory:
    data/hindi_words.json
    normalized.json
    models/muril_ner_final/
    models/muril_intent_final/
    models/muril_urgency_final/
"""

import json
import re

import torch
import spacy
from spacy.tokenizer import Tokenizer
from spacy.util import compile_infix_regex
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    AutoModelForTokenClassification,
)
import os

print("Current working directory:", os.getcwd())
print("Exists:", os.path.exists("models/muril_intent_final"))
print("Absolute path:", os.path.abspath("models/muril_intent_final"))

# 1. LOAD MODELS (once, at import time)

print("Loading models...")

intent_model = AutoModelForSequenceClassification.from_pretrained("EDA/models/muril_intent_final")
intent_tokenizer = AutoTokenizer.from_pretrained("EDA/models/muril_intent_final")
id2intent = intent_model.config.id2label

urgency_model = AutoModelForSequenceClassification.from_pretrained("EDA/models/muril_urgency_final")
urgency_tokenizer = AutoTokenizer.from_pretrained("EDA/models/muril_urgency_final")
id2urgency = urgency_model.config.id2label

ner_model = AutoModelForTokenClassification.from_pretrained("EDA/models/muril_ner_final")
ner_tokenizer = AutoTokenizer.from_pretrained("EDA/models/muril_ner_final")
id2ner = ner_model.config.id2label

intent_model.eval()
urgency_model.eval()
ner_model.eval()

print("Models loaded.")


# 2. WEEK 1 — LANGUAGE IDENTIFICATION

with open("./data/hindi_words.json", "r", encoding="utf-8") as f:
    hindi_words = set(json.load(f))

try:
    import nltk
    nltk.download("words", quiet=True)
    from nltk.corpus import words
    english_vocab = set(w.lower() for w in words.words())
except LookupError:
    english_vocab = set()

domain_english_words = {
    "emi", "app", "kyc", "documents", "sms", "online", "email", "atm",
    "pdf", "processing", "website", "details", "upload", "restructure",
    "download", "existing", "asap", "frustrating", "noc", "holidays",
    "hours", "cibil", "cvv", "contactless", "rewards", "points",
    "autopay", "records", "fatca", "alerts", "nach"
}
english_vocab.update(domain_english_words)


def tag_tokens(sentence):
    """Tags each word in a sentence as Hindi (HI), English (EN), or Unknown (UNK)."""
    tokens = re.findall(r"[a-zA-Z]+", sentence.lower())
    tagged = []
    for tok in tokens:
        if tok in hindi_words:
            tagged.append((tok, "HI"))
        elif tok in english_vocab:
            tagged.append((tok, "EN"))
        else:
            tagged.append((tok, "UNK"))
    return tagged



# 3. WEEK 2 — NORMALIZATION + CUSTOM TOKENIZATION


with open("./data/normalized.json", "r", encoding="utf-8") as f:
    norm_dict = json.load(f)

_canonical_forms_cache = list(set(norm_dict.values()))

MIN_LENGTH_FOR_FUZZY = 4    


def _levenshtein(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def _fuzzy_normalize(word, canonical_forms, max_distance=1):
    """Falls back to edit-distance matching only for words >= 5 chars,
    only against known canonical Hindi forms. Returns word unchanged if
    no confident match is found."""
    if len(word) < MIN_LENGTH_FOR_FUZZY:
        return word
    best_match, best_dist = None, max_distance + 1
    for canonical in canonical_forms:
        if len(canonical) < MIN_LENGTH_FOR_FUZZY or canonical[0] != word[0]:
            continue
        dist = _levenshtein(word, canonical)
        if dist <= max_distance and dist < best_dist:
            best_dist, best_match = dist, canonical
    return best_match if best_match else word


def normalize_ticket(text):
    """Lowercases and maps any word to its canonical spelling.
    TIER 1: exact dictionary lookup. TIER 2: fuzzy fallback (edit distance, >=5 chars only)."""
    def replace(match):
        word = match.group(0)
        lower = word.lower()
        if lower in norm_dict:
            return norm_dict[lower]
        return _fuzzy_normalize(lower, _canonical_forms_cache)

    return re.sub(r"[a-zA-Z]+", replace, text)


_nlp = spacy.blank("en")


def _presplit_glued_numbers(text):
    """card4521 -> card 4521 ; EMI2000 -> EMI 2000"""
    text = re.sub(r"([a-zA-Z])(\d)", r"\1 \2", text)
    text = re.sub(r"(\d)([a-zA-Z])", r"\1 \2", text)
    return text


def _build_custom_tokenizer(nlp):
    """Wraps spaCy's tokenizer: removes hyphen from infix-splitting rules so
    alpha-hyphen-alpha sequences (e-KYC, top-up, co-applicant) stay as one token."""
    infixes = [pattern for pattern in nlp.Defaults.infixes if "-" not in pattern]
    infix_re = compile_infix_regex(infixes)
    return Tokenizer(
        nlp.vocab,
        prefix_search=nlp.tokenizer.prefix_search,
        suffix_search=nlp.tokenizer.suffix_search,
        infix_finditer=infix_re.finditer,
        token_match=nlp.tokenizer.token_match,
    )


_custom_tok = _build_custom_tokenizer(_nlp)


def _merge_repeated_punctuation(doc):
    """Collapses runs of identical punctuation tokens into a single token
    (urgent ! ! ! -> urgent !!!)."""
    tokens = [t.text for t in doc]
    merged = []
    i = 0
    while i < len(tokens):
        cur = tokens[i]
        if cur in "!?.":
            j = i
            while j < len(tokens) and tokens[j] == cur:
                j += 1
            run_len = j - i
            merged.append(cur * run_len if run_len > 1 else cur)
            i = j
        else:
            merged.append(cur)
            i += 1
    return merged


def tokenize_ticket(text):
    """Full custom tokenization pipeline for one ticket."""
    text = _presplit_glued_numbers(text)
    doc = _custom_tok(text)
    return _merge_repeated_punctuation(doc)



# 4. WEEK 3 — NAMED ENTITY RECOGNITION


def extract_entities(text):
    """Runs the fine-tuned MuRIL NER model and groups B-/I- predictions
    into clean entities, e.g. {'PRODUCT': ['home loan'], 'AMOUNT': ['5000']}."""
    tokens = text.split()

    inputs = ner_tokenizer(tokens, is_split_into_words=True, return_tensors="pt", truncation=True)

    with torch.no_grad():
        outputs = ner_model(**inputs)

    predictions = torch.argmax(outputs.logits, dim=2)[0].tolist()
    word_ids = inputs.word_ids()

    word_level_tags = []
    previous_word_idx = None
    for idx, word_idx in zip(predictions, word_ids):
        if word_idx is None or word_idx == previous_word_idx:
            continue
        tag = id2ner[idx]
        word_level_tags.append((tokens[word_idx], tag))
        previous_word_idx = word_idx

    entities = {}
    current_entity_words = []
    current_entity_type = None

    for word, tag in word_level_tags:
        if tag.startswith("B-"):
            if current_entity_type:
                entities.setdefault(current_entity_type, []).append(" ".join(current_entity_words))
            current_entity_type = tag[2:]
            current_entity_words = [word]
        elif tag.startswith("I-") and current_entity_type == tag[2:]:
            current_entity_words.append(word)
        else:
            if current_entity_type:
                entities.setdefault(current_entity_type, []).append(" ".join(current_entity_words))
            current_entity_type = None
            current_entity_words = []

    if current_entity_type:
        entities.setdefault(current_entity_type, []).append(" ".join(current_entity_words))

    return entities



# 5. WEEK 4 — INTENT & URGENCY CLASSIFICATION


def predict_intent(text):
    """Returns predicted intent, top-1 confidence, and the margin between
    the top-1 and top-2 predictions (margin is the more reliable signal
    for routing decisions — see Week 5 notes on confidence calibration)."""
    inputs = intent_tokenizer(text, return_tensors="pt", truncation=True, padding=True)

    with torch.no_grad():
        outputs = intent_model(**inputs)

    probs = torch.softmax(outputs.logits, dim=1)[0]
    top2 = torch.topk(probs, 2)

    predicted_id = top2.indices[0].item()
    top1_prob = top2.values[0].item()
    top2_prob = top2.values[1].item()
    margin = top1_prob - top2_prob

    return {
        "intent": id2intent[predicted_id],
        "confidence": round(top1_prob, 3),
        "margin": round(margin, 3),
    }


def predict_urgency(text):
    """Returns predicted urgency, top-1 confidence, and top-1/top-2 margin."""
    inputs = urgency_tokenizer(text, return_tensors="pt", truncation=True, padding=True)

    with torch.no_grad():
        outputs = urgency_model(**inputs)

    probs = torch.softmax(outputs.logits, dim=1)[0]
    top2 = torch.topk(probs, 2)

    predicted_id = top2.indices[0].item()
    top1_prob = top2.values[0].item()
    top2_prob = top2.values[1].item()
    margin = top1_prob - top2_prob

    return {
        "urgency": id2urgency[predicted_id],
        "confidence": round(top1_prob, 3),
        "margin": round(margin, 3),
    }



# 6. WEEK 5 — CONFIDENCE-BASED ROUTING


DEPARTMENT_MAP = {
    "loan_status_delay": "Loans Team",
    "card_issue": "Cards Team",
    "payment_emi_issue": "Payments Team",
    "account_kyc": "KYC/Compliance Team",
    "general": "General Support",
}

# Empirically calibrated (see Week 5 notes): raw softmax confidence on the
# intent model is poorly calibrated (near-constant per class), so routing
# decisions use the top1/top2 margin instead, which spreads meaningfully
# across genuinely clear vs. genuinely ambiguous tickets.
DEFAULT_INTENT_MARGIN_THRESHOLD = 0.10


def process_ticket(raw_text, intent_margin_threshold=DEFAULT_INTENT_MARGIN_THRESHOLD):
    """
    Runs the full pipeline on one raw Hinglish support ticket and returns
    a structured result: language tags, normalized text, extracted entities,
    predicted intent + urgency, and a routing decision.
    """
    language_tags = tag_tokens(raw_text)
    normalized_text = normalize_ticket(raw_text)
    tokens = tokenize_ticket(normalized_text)
    entities = extract_entities(raw_text)
    intent_result = predict_intent(raw_text)
    urgency_result = predict_urgency(raw_text)

    if intent_result["margin"] < intent_margin_threshold:
        routing_status = "needs_human_review"
        routing_department = None
        suggested_department = DEPARTMENT_MAP.get(intent_result["intent"], "Unknown")
    else:
        routing_status = "routed"
        routing_department = DEPARTMENT_MAP.get(intent_result["intent"], "Unknown")
        suggested_department = None

    return {
        "original_text": raw_text,
        "normalized_text": normalized_text,
        "tokens": tokens,
        "language_tags": language_tags,
        "entities": entities,
        "intent": {
            "predicted": intent_result["intent"],
            "confidence": intent_result["confidence"],
            "margin": intent_result["margin"],
        },
        "urgency": {
            "predicted": urgency_result["urgency"],
            "confidence": urgency_result["confidence"],
            "margin": urgency_result["margin"],
        },
        "routing": {
            "status": routing_status,
            "department": routing_department,
            "suggested_department": suggested_department,
        },
    }



# Quick manual test — run this file directly to sanity-check the pipeline


if __name__ == "__main__":
    test_tickets = [
        "mera loan abhi tak approve nahi hua, application submit kiye 15 din ho gaye. urgent chahiye reply.",
        "card block ho gaya hai, urgent help chahiye asap",
        "mera signature update karna hai bank records mein",
    ]

    for ticket in test_tickets:
        result = process_ticket(ticket)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("=" * 80)
