# Hindi-English Support Ticket Router
## Project Handoff Guide — Week 4 Summary & Week 5 Goals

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

## Week 3 Recap — Named Entity Recognition (Complete)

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

## Week 4 — What We Did (Complete)

**Goal of Week 4:** Turn the pipeline from "text analysis" into an actual **decision-maker** — predict which department a ticket goes to (intent) and how urgent it is, using the same classical-vs-transformer comparison pattern as Week 3.

No new manual labeling was needed — `tickets.csv` already had `intent` and `urgency` columns from Week 1.

### 1. Intent Classification

**Classical baseline (TF-IDF + SVM):**
- Result: **0.800 accuracy**
- Weakest categories: `general` (F1 0.625) and `payment_emi_issue` (F1 0.700)
- Tried tuning TF-IDF settings (min_df, max_df, sublinear_tf) — accuracy stayed flat at 0.800, confirming this wasn't a tuning problem
- Error analysis showed the mistakes were genuine semantic overlaps — money-related categories (`payment_emi_issue`, `account_kyc`, `loan_status_delay`) all share vocabulary like "credit," "debit," "refund," which a keyword-counting model can't distinguish without context

**Fine-tuned MuRIL:**
- Result: **0.960 accuracy** — a 16-point jump over the classical baseline
- Biggest improvements were exactly on the categories that struggled before: `general` (0.625 → 0.941) and `payment_emi_issue` (0.636 → 0.952)
- Confirms the diagnosis: this was a context-understanding problem, and a pretrained transformer solves it because it understands meaning, not just word overlap

### 2. Urgency Scoring

**Classical baseline (TF-IDF + SVM, class-weighted):**
- Result: **0.680 accuracy**
- `medium` was the weakest category (F1 0.545) — inherently the fuzziest bucket, similar to `general` in intent
- Error review showed several mistakes were arguably mislabeled tickets rather than model errors — urgency labeling is more subjective than intent labeling

**Fine-tuned MuRIL — hit a real bug first:**
- First attempt completely collapsed: model predicted only `low`/`high`, never `medium` (0.000 F1 on medium), overall accuracy dropped to 0.600 — worse than the classical baseline
- Root cause: HuggingFace's default `Trainer` doesn't automatically account for class imbalance in its loss function (unlike scikit-learn's `class_weight="balanced"`) — the model found it could get an acceptable loss score by just avoiding the ambiguous `medium` class entirely
- Fixed by writing a custom `WeightedTrainer` with class-weighted cross-entropy loss, forcing the model to actually learn to predict `medium`

**Result after the fix:**
- **0.680 accuracy — tied with the classical baseline**, `medium` no longer collapsed (F1 0.467)

### Final Comparison — Classical vs. MuRIL

| Task | TF-IDF/SVM | MuRIL | Winner |
|---|---|---|---|
| Intent classification | 0.800 | **0.960** | MuRIL — clear win |
| Urgency scoring | 0.680 | 0.680 | Tie |

### Key Finding (important — document this in any write-up)
Intent and urgency behaved differently under the same transformer upgrade, and that difference is itself informative: **intent classification improved dramatically because the errors were a genuine context-understanding gap; urgency scoring did not improve because the ceiling is inherent label ambiguity** (particularly the ill-defined `medium` category), not model capability. A more powerful model cannot outperform noisy ground truth. Recognizing when a bigger model won't help — and correctly diagnosing why — is as important a finding as the cases where it does help.

### Week 4 Deliverables
| Item | Status |
|---|---|
| Intent classifier — TF-IDF+SVM baseline | Done — `models/intent_svm_baseline.pkl`, `models/intent_svm_report.json` |
| Intent classifier — MuRIL fine-tuned | Done — `models/muril_intent_final/`, `models/muril_intent_report.json` |
| Urgency classifier — TF-IDF+SVM baseline | Done |
| Urgency classifier — MuRIL fine-tuned (class-weighted) | Done — `models/muril_urgency_final/`, `models/muril_urgency_report.json` |
| Comparison analysis | Done (table above) |

---

## Week 5 — What's Next: Confidence-Based Routing, Dashboard & Evaluation

### The Goal
This is the final integration week — connecting every stage built so far (language ID → normalization/tokenization → NER → intent + urgency classification) into one working pipeline that takes a raw ticket and produces a routing decision, with a way to see it in action.

### Why This Matters
Everything up to now has been built and evaluated stage by stage in isolation. Week 5 is where it becomes an actual end-to-end **system** — the deliverable the whole project has been building toward.

### What to Build

**1. Confidence-based routing logic**
- Run a ticket through the full pipeline: language tagging → normalization → tokenization → NER → intent prediction → urgency prediction
- If the intent classifier's confidence is below a chosen threshold, flag the ticket as "needs human review" instead of auto-routing (using the MuRIL intent model's prediction probabilities)
- Route confidently-classified tickets to the department matching their predicted intent

**2. Streamlit dashboard**
- Input: paste/upload a raw Hinglish ticket
- Output: show the language-tagged tokens, extracted entities (product/amount/duration/issue type), predicted intent + confidence, predicted urgency, and the final routing decision

**3. Final evaluation write-up**
- Consolidate every metric from Weeks 1-4 into one summary document:
  - Language ID: 73.20% (LinCE benchmark)
  - NER: CRF 0.879 / MuRIL 0.927 micro F1
  - Intent: TF-IDF 0.800 / MuRIL 0.960 accuracy
  - Urgency: TF-IDF 0.680 / MuRIL 0.680 accuracy
- Include an honest limitations section (I-AMOUNT untested, urgency label subjectivity, synthetic/self-authored dataset)

### What "Done" Looks Like for Week 5
- A single function/pipeline that takes raw ticket text and returns a full structured result (entities, intent, urgency, routing decision)
- A working Streamlit dashboard demonstrating it
- A consolidated final report covering all 5 weeks

### How to Approach It
1. Start with the pipeline function first (no UI yet) — chain together the saved models from Weeks 1-4 (`models/muril_intent_final`, `models/muril_urgency_final`, the NER model, the normalization/tokenizer functions) and test it on a few raw tickets end-to-end
2. Once the pipeline function works reliably, wrap it in a simple Streamlit interface
3. Write the final consolidated report last, once everything is confirmed working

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
| `models/intent_svm_baseline.pkl`, `models/intent_tfidf_vectorizer.pkl`, `models/intent_svm_report.json` | TF-IDF+SVM intent classifier + report |
| `models/muril_intent_final/`, `models/muril_intent_report.json` | Fine-tuned MuRIL intent classifier + report |
| `models/muril_urgency_final/`, `models/muril_urgency_report.json` | Fine-tuned MuRIL urgency classifier (class-weighted) + report |

---

## Quick Reference — Project Roadmap

| Week | Focus | Status |
|---|---|---|
| 1 | Language identification (Hindi/English word tagging) | Complete |
| 2 | Normalization + custom tokenization | Complete |
| 3 | Named entity recognition (CRF vs. MuRIL) | Complete |
| 4 | Intent classification + urgency scoring (TF-IDF vs. MuRIL) | Complete |
| 5 | Confidence-based routing, dashboard, evaluation | Up next |
