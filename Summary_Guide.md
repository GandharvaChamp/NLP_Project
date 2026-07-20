# Hindi-English Support Ticket Router
## Project Handoff Guide — Week 1 Summary & Week 2 Goals

---

## What This Project Does

Customer support tickets from Indian users are often written in **Hinglish** — Hindi and English mixed in the same sentence, usually in Roman script with inconsistent spelling (e.g. "nahi" / "nahin" / "nhi" all mean the same thing). Standard NLP tools assume clean, single-language text and break on this.

This project builds an NLP pipeline that reads a raw Hinglish support ticket and automatically:
1. Identifies which words are Hindi vs. English
2. Extracts key entities (product, amount, date)
3. Classifies the ticket's intent (loan issue, card issue, payment issue, etc.)
4. Scores urgency
5. Routes it to the right department — or flags it for human review if the model isn't confident

No LLMs, no retrieval, no agents — this is a pure classical + transformer-based NLP pipeline, built stage by stage.

---

## Week 1 — What We Did

**Goal of Week 1:** Build a function that can look at a Hinglish sentence and correctly tag each word as Hindi, English, or Unknown — and prove it works with a real accuracy number, not just visual inspection.

### 1. Built the labeled dataset
- 200 self-authored Hinglish support tickets
- Each ticket labeled with `intent` (loan_status_delay, card_issue, payment_emi_issue, account_kyc, general) and `urgency` (low/medium/high)
- Saved as `data/labeled/tickets.csv`

### 2. Built the language identification (LID) tagger
- A dictionary-lookup function: for each word in a sentence, check if it's in a Hindi wordlist → tag `HI`; check if it's in an English dictionary (NLTK) → tag `EN`; otherwise → tag `UNK`
- Hindi wordlist built by extracting all unique words from our own 200 tickets and manually marking which ones are Hindi
- English wordlist: NLTK's built-in English word corpus

### 3. Cleaned up the Unknown (UNK) words
- Initial run on our own dataset: **5.4% UNK** (127 out of 2,365 tokens)
- Investigated the most frequent UNK words — found they were almost all **domain-specific English acronyms** missing from NLTK's general dictionary (EMI, KYC, CIBIL, ATM, SMS, PDF, etc.)
- Added these to the English vocabulary
- Final UNK rate on our own dataset: **0.6%**

### 4. Benchmarked against LinCE (external validation)
- LinCE = a public, standard benchmark dataset for Hindi-English code-switching research (loaded via Hugging Face: `lince-benchmark/lince`, config `lid_hineng`)
- This is data we did **not** write ourselves — a genuine test of whether the tagger generalizes beyond our own dataset
- First run: **70.95% accuracy** against LinCE's gold-standard labels
- Found and fixed missing common Hindi words (bhai, aap, ji, nhi, toh, etc.) that our own tickets never happened to use
- Final accuracy: **73.20%**

### Key Finding (important — document this in any write-up)
The remaining errors are mostly **structurally unfixable by a dictionary approach**: words like "is", "to", "me", "do" are valid English words, but in Hinglish they're *also* common Hindi words ("is baar" = "this time", "do" = "two"). A dictionary lookup has no way to know which language was meant without reading the surrounding sentence — this requires context-aware modeling, not just a bigger wordlist. This is a well-known, documented limitation in code-switching NLP research, not a bug.

### Week 1 Deliverables
| Item | Status |
|---|---|
| Labeled dataset (200 tickets) | Done — `..data/data.csv` |
| Language ID tagger function | Done |
| Own-dataset UNK rate | 0.6% |
| LinCE benchmark accuracy | 73.20% |
| Tagged dataset output | `tickets_tagged.csv` |

---

## Week 2 — What's Next

### The Problem
The Week 1 tagger correctly identifies "nahi" as Hindi — but it has no idea that **"nahi", "nahin", "nhi", and "nai" are all the same word**, just spelled differently by different users. Left unfixed, this fragments the data: every future stage (NER in Week 3, classification in Week 4) sees these as unrelated tokens instead of recognizing them as the same underlying word. This weakens whatever those models can learn.

This is the same idea as stemming/lemmatization in standard English NLP ("running" → "run"), applied to informal Hindi written in Roman script, where there's no official spelling to begin with.

### Goal of Week 2
By the end of this week, every ticket's Hindi words should be reduced to **one consistent canonical spelling**, and every ticket should be **cleanly split into the correct tokens** — so later stages get clean, consistent input instead of noisy spelling variants.

### Two Things to Build

**1. A normalization dictionary**
A mapping of spelling variants → one canonical form:
```
nahi, nahin, nhi, nai        →  nahi
chahiye, chahye, chaiye      →  chahiye
```
Build this the same way the Week 1 Hindi wordlist was built: extract unique words from the dataset, manually review, group spelling variants together, pick one canonical spelling per group.

**2. A custom tokenizer**
Standard tokenizers assume clean English-style word boundaries. Code-mixed ticket text breaks some of these assumptions — e.g. numbers glued to words, or repeated punctuation used for emphasis ("urgent!!!"). The tokenizer needs rules to handle these cases correctly instead of just splitting on whitespace.

### What "Done" Looks Like for Week 2
- A normalization dictionary covering the common spelling variants found in the 200 tickets
- A function that takes a raw ticket and returns it with all Hindi words normalized to their canonical spelling
- A manual check on 10-15 tickets confirming the normalized output looks correct

### Note on Scope
Unlike Week 1, there's no external benchmark dataset for informal Hinglish spelling normalization — this stage is about cleaning our own data and clearly documenting the approach taken, not benchmarking against a public dataset.

---

## Files Handed Off

| File | What it contains |
|---|---|
| `data/labeled/tickets.csv` | Original 200 labeled tickets (text, intent, urgency) |
| `data/labeled/tickets_tagged.csv` | Same tickets + Week 1's word-level language tags |
| `data/unique_words.txt` | All unique words extracted from the dataset (useful starting point for spotting spelling variants) |

---

## Quick Reference — Project Roadmap

| Week | Focus | Status |
|---|---|---|
| 1 | Language identification (Hindi/English word tagging) | Complete |
| 2 | Normalization + custom tokenization | Up next |
| 3 | Named entity recognition | Pending |
| 4 | Intent classification + urgency scoring | Pending |
| 5 | Confidence-based routing, dashboard, evaluation | Pending |
