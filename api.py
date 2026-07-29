"""
api.py

FastAPI backend for the Hindi-English Support Ticket Router.
Exposes endpoints to process raw tickets using the models loaded in pipeline.py
and provides a health check status.

Expects the pipeline.py, EDA/models/ (containing fine-tuned MuRIL models), and
data/ (containing vocabulary and normalization files) folders to exist alongside this file.

To run:
    uvicorn api:app --reload --port 8000
Or run directly:
    python api.py
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pipeline import process_ticket

# Initialize FastAPI App
app = FastAPI(
    title="Hinglish Support Ticket Router API",
    description="Backend API for routing Hindi-English customer support tickets using MuRIL models.",
    version="1.0.0",
)

# Enable CORS for all origins to allow React dev server (usually localhost:5173 or localhost:3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Request Model
class TicketRequest(BaseModel):
    text: str

@app.get("/health")
def health():
    """Health check endpoint to verify backend status."""
    return {"status": "ok"}

@app.post("/process")
def process(request: TicketRequest):
    """
    Process ticket text and return classification and routing details.
    
    Accepts: {"text": "..."}
    Returns: JSON structure with intent, urgency, entities, and routing decision.
    """
    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Ticket text cannot be empty."
        )
    try:
        result = process_ticket(request.text)
        return result
    except Exception as e:
        # Wrap any internal processing failure and return 500 status code
        raise HTTPException(
            status_code=500,
            detail=f"Error processing ticket: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    # Allows running directly via `python api.py`
    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)
