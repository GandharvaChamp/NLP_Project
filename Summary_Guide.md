# Hindi-English Support Ticket Router
## Project Handoff Guide — Week 3 Summary & Week 4 Goals

---

## What This Project Does

Customer support tickets from Indian users are often written in **Hinglish** — Hindi and English mixed in the same sentence, usually in Roman script with inconsistent spelling (e.g. "nahi" / "nahin" / "nhi" all mean the same thing). Standard NLP tools assume clean, single-language text and break on this.

This project builds an NLP pipeline that reads a raw Hinglish support ticket and automatically:
1. Identifies which words are Hindi vs. English
2. Extracts key entities (product, amount, duration, issue type)
3. Classifies the ticket's intent (loan issue, card issue, payment issue, etc.)
4. Scores urgency
5. Routes it to the right department — or flags it for human review if the model isn't confident

No LLMs, no retrieval, no agents — this is a pure classical + transformer-based NLP pipeline, built stage by stage.

---

## Week 1 Recap — Language Identification (Complete)

- Built a 200-ticket labeled dataset (`intent`, `urgency`)
- Built a dictionary-lookup Hindi/English word tagger
- Cleaned UNK rate on own dataset: 5.4% → 0.6%
- Benchmarked against LinCE (external, public dataset): **73.20% accuracy**
- Key finding: dictionary lookup hits a ceiling on words valid in both languages ("is", "to", "me", "do") — a context problem, not a vocabulary problem

## Week 2 Recap — Normalization & Tokenization (Complete)

- Built a two-tier normalization system: exact dictionary lookup + a guarded fuzzy-match fallback (edit distance, restricted to words ≥5 characters to avoid false merges) for spelling variants not in the dictionary
- Built a custom tokenizer handling three specific cases: numbers glued to words ("card4521" → "card", "4521"), hyphenated domain terms kept as one token ("e-KYC", "top-up"), and repeated punctuation collapsed ("urgent!!!" stays as one token)

---

## Week 3 — What We Did (Complete)

**Goal of Week 3:** Extract structured information (product, amount, duration, issue type) from raw ticket text, and compare a classical model against a transformer to see which handles this better.

### 1. Manually labeled 250 tickets for Named Entity Recognition
- Used BIO tagging (Begin/Inside/Outside) across 4 entity types: `PRODUCT`, `AMOUNT`, `DURATION`, `ISSUE_TYPE`
- Original 200 tickets + 50 new tickets specifically written to cover the `AMOUNT` category, which had zero examples initially

### 2. Found and fixed several real labeling bugs along the way
- **Consecutive B-PRODUCT bug**: compound products like "credit card" and "home loan" were tagged as two separate entities instead of one — fixed across 22 instances with a script, not manual re-tagging
- **False compounds**: "card statement," "loan account," "account statement" had been incorrectly merged as single products — manually corrected back to separate entities after reviewing context
- **Unmerged hyphenated tokens**: "add-on," "e-KYC," "top-up" were split into 3 tokens instead of 1 in the NER labels, inconsistent with the Week 2 tokenizer — fixed and re-verified
- **Inconsistent ISSUE_TYPE labeling**: "approve" and "processing" were tagged differently in the newer amount-focused tickets vs. the original 200 — found via error analysis on model predictions, then fixed

### 3. Built and evaluated a CRF baseline (classical approach)
- Hand-crafted features: word case/shape, prefix/suffix, position in sentence, previous/next word
- Result: **0.879 micro F1** on held-out test set

### 4. Fine-tuned MuRIL (transformer approach)
- Google's MuRIL (multilingual model pretrained on Indian languages), fine-tuned on the same 200-ticket training set
- Hit a real training bug initially — the model collapsed to predicting only 2 of 8 label classes, with loss barely decreasing across 10 epochs. Root cause: too few optimizer steps (200 examples, batch size 8, 10 epochs = only 250 total steps) for a large pretrained model's classification head to learn from scratch, compounded by accidentally continuing training from the already-broken model state
- Fixed by: smaller batch size (more steps per epoch), higher learning rate, more epochs (30), added warmup, and explicitly reloading a fresh pretrained model before retraining
- Result after fix: **0.927 micro F1** on the same held-out test set

### Final Comparison — CRF vs. MuRIL

| Entity | CRF F1 | MuRIL F1 | Winner |
|---|---|---|---|
| PRODUCT | 0.933 | 0.956 | MuRIL |
| AMOUNT | 1.000 | 1.000 | Tie |
| ISSUE_TYPE | 0.714 | 0.857 | **MuRIL** |
| DURATION | 0.667 | 0.667 | Tie |
| **Micro avg** | **0.879** | **0.927** | **MuRIL** |

**Key finding:** MuRIL's biggest advantage is on `ISSUE_TYPE` — the most context-dependent category (words like "approve," "pending," "processing" whose correct tag depends on surrounding context, not just the word itself). This matches expectations: a pretrained transformer with broader language understanding outperforms a CRF using only local word-shape features specifically on ambiguous, context-sensitive cases.

### Known Limitation (documented, not hidden)
`I-AMOUNT` (multi-word amounts like "2 lakh") had only 3 total examples across the whole dataset, all of which landed in the training split — this sub-case has no test coverage and its real-world accuracy is unverified.

### Week 3 Deliverables
| Item | Status |
|---|---|
| 250 NER-labeled tickets (BIO format) | Done — `ner_labels.json` |
| CRF baseline model + report | Done — `crf_baseline.pkl`, `crf_baseline_report.json` |
| MuRIL fine-tuned model + report | Done — `models/muril_ner_final/`, `muril_ner_report.json` |
| Comparison analysis | Done (table above) |

---

## Week 4 — What's Next: Intent Classification + Urgency Scoring

### The Goal
Weeks 1-3 built the *understanding* layer — the pipeline can now tell what language each word is, produce clean normalized tokens, and pull out structured entities (product, amount, duration, issue type) from raw text. Week 4 is where the pipeline starts making an actual **decision**: which department should this ticket go to, and how urgent is it?

### Why This Matters
This is the step that turns your pipeline from "text analysis" into an actual **router** — the core deliverable of the whole project. The entities extracted in Week 3 become useful *inputs* here: knowing a ticket mentions `PRODUCT: loan` and `ISSUE_TYPE: pending` is a strong signal for predicting the intent `loan_status_delay`.

### Two Models to Build (same classical-vs-transformer comparison pattern as Week 3)

**1. Intent Classification**
- Predicts which of your 5 intent categories (loan_status_delay, card_issue, payment_emi_issue, account_kyc, general) a ticket belongs to
- Two approaches to compare:
  - TF-IDF + SVM (fast, interpretable baseline)
  - Fine-tuned MuRIL/IndicBERT (same model family as Week 3, likely to again outperform on context-dependent tickets)

**2. Urgency Scoring**
- Predicts low/medium/high urgency
- Built using features like: intensifier words ("urgent," "turant"), repeated punctuation, whether money has already been affected (vs. just a status question), and the entities extracted in Week 3

### What "Done" Looks Like for Week 4
- Both models trained and evaluated on the same train/test split methodology as Week 3 (for consistency)
- A precision/recall/F1 comparison table, same format as Week 3's CRF-vs-MuRIL table
- A clear decision: which approach (or combination) becomes the production model

### How to Approach It
1. Start with the **labeled data you already have** — your `tickets.csv` already has `intent` and `urgency` columns from Week 1, so no new manual labeling is required this week (unlike Week 3, which needed fresh NER labels)
2. Build the TF-IDF + SVM baseline first — fast to train, gives you an immediate number to improve on
3. Fine-tune MuRIL on the same split
4. Optionally: test whether adding Week 3's extracted entities as extra features improves either model — this is a good way to show the pipeline's stages actually build on each other, not just run independently

---

## Files Handed Off

| File | What it contains |
|---|---|
| `data/labeled/tickets.csv` | 250 labeled tickets (text, intent, urgency) |
| `data/labeled/tickets_tagged.csv` | Tickets + Week 1's word-level language tags |
| `data/unique_words.txt` | Unique words extracted from the dataset |
| `ner_labels.json` | 250 tickets, BIO-tagged for NER (Week 3) |
| `crf_baseline.pkl`, `crf_baseline_report.json` | CRF NER model + evaluation report |
| `models/muril_ner_final/`, `muril_ner_report.json` | Fine-tuned MuRIL NER model + evaluation report |

---

## Quick Reference — Project Roadmap

| Week | Focus | Status |
|---|---|---|
| 1 | Language identification (Hindi/English word tagging) | Complete |
| 2 | Normalization + custom tokenization | Complete |
| 3 | Named entity recognition (CRF vs. MuRIL) | Complete |
| 4 | Intent classification + urgency scoring | Up next |
| 5 | Confidence-based routing, dashboard, evaluation | Pending |
