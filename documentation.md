# Project Documentation: Hinglish Support Ticket Router

This document provides a technical walkthrough and overview of the two-part system designed to route multilingual support tickets written in Hinglish (Hindi-English mix) using fine-tuned MuRIL models.

---

## 1. System Architecture

The application is structured into two main components:
- **FastAPI Backend (`api.py`)**: Imports the existing end-to-end `pipeline.py` to run inference models (Language ID, Tokenization, Normalization, NER, Intent, and Urgency) once during import time. It exposes clean REST interfaces.
- **React Frontend (`/frontend`)**: A lightweight Single Page Application (SPA) powered by Vite, utilizing functional React components, hooks, and plain CSS for a minimalist, flat dashboard.

```mermaid
graph TD
    User([User App Browser]) -->|GET /health| API[FastAPI Server]
    User -->|POST /process| API
    API -->|Import & Call| Pipeline[pipeline.py]
    Pipeline -->|Loads| Vocabulary[data/hindi_words.json]
    Pipeline -->|Loads| Norms[data/normalized.json]
    Pipeline -->|Inference| Models[EDA/models/muril_*_final]
```

---

## 2. Backend Documentation (`api.py`)

The backend is written in [api.py](file:///c:/Users/Gandharva%20Khedekar/OneDrive/Desktop/Pro/NLP_Project/api.py). It serves as the bridge between client HTTP requests and Python-based deep learning inference.

### Key Details & Code Blocks

#### Imports & Initializations
Imports FastAPI modules, CORS middleware configuration, and the `process_ticket` module from the workspace pipeline:
```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pipeline import process_ticket
```

#### CORS Configuration
Configured to allow all origins (`allow_origins=["*"]`) so that the React client (which runs on a separate Vite port, usually `5173`) can communicate with it during local development without triggering CORS blockages.

#### Endpoints

* **`GET /health`**
  - **Description**: Verifies if the backend server is running and reachable.
  - **Response**: `{"status": "ok"}`
  
* **`POST /process`**
  - **Description**: Takes a raw support ticket, performs all NLP normalization and classification tasks, and yields routing recommendations.
  - **Request Schema (`TicketRequest`)**:
    ```json
    {
      "text": "string"
    }
    ```
  - **Exception Wrapping**: The processing call is wrapped in a `try/except` block. Any failure (e.g., model load error, resource exhaustion, internal pipeline failures) is converted into a standard HTTP 500 error:
    ```python
    try:
      result = process_ticket(request.text)
      return result
    except Exception as e:
      raise HTTPException(status_code=500, detail=f"Error processing ticket: {str(e)}")
    ```

---

## 3. Frontend Documentation (`/frontend`)

The frontend is a single-page React client styled with vanilla CSS. It uses custom components to visualize all structured responses returned by the router backend.

### Component Design Breakdown

#### `LanguageTags` Component
Renders the tokenized words of the ticket as inline colored tags to represent code-switching (language switching).
- **Hindi (HI)**: Soft red tag (`background: #fee2e2`, `color: #991b1b`)
- **English (EN)**: Soft blue/indigo tag (`background: #e0e7ff`, `color: #3730a3`)
- **Unknown (UNK)**: Soft gray tag (`background: #f3f4f6`, `color: #4b5563`)

#### `EntityChips` Component
Filters and renders extracted entities dynamically. Entities are grouped into predefined categories:
- `PRODUCT` (Soft purple pill)
- `AMOUNT` (Soft green pill)
- `DURATION` (Soft blue pill)
- `ISSUE_TYPE` (Soft amber pill)

#### `ConfidenceBar` Component
Renders a custom horizontal progress bar that fills up according to the predicted confidence (from 0% to 100%).
- **Intent**: Styled in standard Indigo accent. Shows the secondary confidence margin below.
- **Urgency**: Dynamically color-coded based on the predicted label:
  - `low` -> Gray bar (`#8b949e`)
  - `medium` -> Amber bar (`#d97706`)
  - `high` / `urgent` -> Red bar (`#dc2626`)

#### `RoutingCard` Component
The main visual focus of the application. Highlights the final action taken by the routing system:
- **Routed Successfully (`status: "routed"`)**: Renders a **green-bordered** card displaying the target department (e.g., `Loans Team`, `Cards Team`).
- **Needs Human Review (`status: "needs_human_review"`)**: Renders an **amber-bordered** card flagging the ticket for manual review. It lists the suggested fallback department and provides a secondary warning explaining that the intent confidence margin fell below the threshold.

---

## 4. UI Layout & Styling System (`index.css`)

The styles are managed in a single, high-quality stylesheet: [index.css](file:///c:/Users/Gandharva%20Khedekar/OneDrive/Desktop/Pro/NLP_Project/frontend/src/index.css).

### Design Architecture
- **Modern Palette**: Tailored colors with a clean Indigo theme (`#4f46e5`).
- **Typography**: Uses the Google Fonts `Inter` typeface for maximum sans-serif readability.
- **No Clutter**: Completely flat aesthetic—no drop shadows, heavy gradients, or visual noise. Clean borders (`1px solid #e5e7eb`) define the container card shapes.
- **Two-Column Responsive Grid**:
  ```css
  .app-grid {
    display: grid;
    grid-template-columns: 1.1fr 0.9fr;
    gap: 40px;
  }
  @media (max-width: 768px) {
    .app-grid {
      grid-template-columns: 1fr;
    }
  }
  ```
  This grid holds the raw input text forms, preset chips, and extracted language tags/entities in the left column, while placing the decision panel metrics and routing cards in the right column.

---

## 5. Orchestration Scripts (`run_app.bat`)

To simplify launching both services simultaneously, a Windows batch script [run_app.bat](file:///c:/Users/Gandharva%20Khedekar/OneDrive/Desktop/Pro/NLP_Project/run_app.bat) was created in the root directory.

- **Venv Auto-Activation**: Checks for `.venv\Scripts\activate.bat` to automatically source virtual environment dependencies.
- **Parallel Spawning**: Uses the `start` command to run the backend server (`uvicorn` on port `8000`) and the frontend client dev server (`npm run dev` on port `5173`) in separate, parallel CMD windows.
