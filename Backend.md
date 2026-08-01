# Hindi-English Support Ticket Router

A production-clean support ticket routing application built with a **FastAPI** backend and a minimal **React** frontend. It leverages fine-tuned MuRIL models to perform:
1. **Language Identification**: Labels words as Hindi (`HI`), English (`EN`), or Unknown (`UNK`).
2. **Normalization & Custom Tokenization**: Maps phonetic Hinglish variations to canonical forms.
3. **Named Entity Recognition (NER)**: Extracts key entities like `PRODUCT`, `AMOUNT`, `DURATION`, and `ISSUE_TYPE`.
4. **Intent & Urgency Classification**: Evaluates intent margin and confidence to make routing decisions.
5. **Confidence-Based Routing**: Auto-routes to specific teams (e.g., Loans, Cards, Payments) or flags for human review.

---

## Running the Application

### 1. Start the FastAPI Backend

#### Requirements
Install dependencies using pip:
```bash
pip install fastapi uvicorn pydantic transformers torch spacy
```
Make sure python packages for tokenizers are configured. The app loads models from `EDA/models/` and mappings from `data/`.

#### Start Server
From the project root directory, run:
```bash
uvicorn api:app --reload --port 8000
```
Or execute the script directly:
```bash
python api.py
```
Verify the API is running by visiting [http://localhost:8000/health](http://localhost:8000/health) in your browser. It should return `{"status": "ok"}`.

---

### 2. Start the React Frontend

#### Requirements
Navigate to the `frontend/` directory and install npm dependencies:
```bash
cd frontend
npm install
```

#### Run Dev Server
Start the local Vite server:
```bash
npm run dev
```
Open the provided URL (typically [http://localhost:5173](http://localhost:5173)) in your web browser.

---

## Directory Structure

```text
NLP_Project/
├── api.py                  # FastAPI Backend API entry point
├── pipeline.py             # Existing inference code loading MuRIL models
├── data/                   # Vocabulary files (hindi_words.json, normalized.json)
├── EDA/
│   └── models/             # Fine-tuned model checkpoints (intent, urgency, NER)
└── frontend/               # Single-page React application
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx         # React UI Components
        └── index.css       # Clean styling
```
