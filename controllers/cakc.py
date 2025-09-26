# backend/app.py
from asyncio.log import logger
from fastapi import FastAPI, HTTPException, APIRouter, Request
from pydantic import BaseModel
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import json
import random

# Router
router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Load questions from JSON file
with open("./data/casa.txt", "r", encoding="utf-8") as f:
    data = json.load(f)
    print("Root data type:", type(data))
    print("Root data:", data)
    
    if isinstance(data, list):
        print("First item type:", type(data[0]) if data else "Empty list")
        print("First item:", data[0] if data else "No items")
    elif isinstance(data, dict):
        print("Keys:", list(data.keys()))

class Question(BaseModel):
    id: str
    topic: str
    original_question: str
    rephrased_questions: list[str]
    options: dict
    answer: str
    explanation: str
    long_explanation: str

# --- Get a random question, then pick a random reframe ---
@router.get("/random-question-reframe")
async def get_random_question_reframe():
    if not data:
        raise HTTPException(status_code=404, detail="No questions available")

    # Pick a random question
    chosen_question = random.choice(data)

    # Ensure it has rephrased questions
    if not chosen_question.get("rephrased_questions"):
        raise HTTPException(status_code=400, detail="No rephrased questions available for this question")

    # Pick a random reframe
    selected_reframe = random.choice(chosen_question["rephrased_questions"])
    logger.info(f"Serving QID={chosen_question['id']} with reframe='{selected_reframe}'")

    return {
        "id": chosen_question["id"],
        "topic": chosen_question["topic"],
        "original_question": chosen_question["original_question"],
        "selected_rephrased_question": selected_reframe,
        "options": chosen_question["options"],
        "answer": chosen_question["answer"],
        "explanation": chosen_question["explanation"],
        "long_explanation": chosen_question["long_explanation"],
    }

# Optional test page with Jinja2
@router.get("/cakc", response_class=HTMLResponse)
async def reframe_page(request: Request):
    return templates.TemplateResponse("cakc.html", {"request": request})

# Create FastAPI app
app = FastAPI(title="Random Question + Reframe Service")
app.include_router(router)

# Run: uvicorn backend.app:app --reload
