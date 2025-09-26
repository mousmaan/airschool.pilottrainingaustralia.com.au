from asyncio.log import logger
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import json
import random
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from typing import Optional

router = APIRouter()
templates = Jinja2Templates(directory="templates")

TOPIC_CYCLE_ORDER = [
    "Constant_speed_units",
    "Undercarriage_system",
    "Propellers",
    "Power_Plants",
    "Hydraulic_System_Components",
    "Aircraft_systems",
    "Barometric_flight_instruments",
    "Gyroscopic_flight_instruments",
    "Direct_reading_magnetic_compass",
    "diagram"
]
API_BASE_URL = "https://airschool.pilottrainingaustralia.com.au"  # change if deployed

def normalize_image_path(img: str) -> str:
    if not img:
        return None
    img = img.strip()
    if img.startswith("http") or img.startswith("data:"):
        return img  # already a full URL or base64
    if img.startswith("./"):
        img = img.replace("./", "/")  # convert ./static/19.png → /static/19.png
    return f"{API_BASE_URL}{img}"

# Unified schema
class Question(BaseModel):
    id: str
    question: str
    options: dict
    answer: str
    explanation: str
    long_explanation: str
    topic: str
    images: Optional[str] = None
    sub_topic: str

# Track memory of served questions
asked_questions_by_topic = {topic: set() for topic in TOPIC_CYCLE_ORDER}

# --- Loader for question.txt ---
def load_questions():
    data_path = Path("./data")
    all_questions = []

    # Load questions from the single source file
    q_file = data_path / "question.txt"
    if q_file.exists():
        with open(q_file, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        # Handle both list and dictionary formats
        if isinstance(raw_data, dict) and "questions" in raw_data:
            questions_list = raw_data["questions"]
        elif isinstance(raw_data, list):
            questions_list = raw_data
        else:
            questions_list = []


        for q in questions_list:
            # For each question, randomly choose between the original and rephrased versions if available
            question_text = random.choice(q.get("rephrased_questions", [q.get("original_question")])) or q["question"]

            all_questions.append({
                "id": q["id"],
                "question": question_text,
                "options": q["options"],
                "answer": q["answer"],
                "explanation": q.get("explanation", ""),
                "long_explanation": q.get("long_explanation", ""),
                "topic": q["topic"],
                "sub_topic": q["sub_topic"],
                "images": normalize_image_path(q.get("images")) # optional
            })

    return all_questions

# Load all questions at startup
questions_data = load_questions()

# --- API Endpoints ---
@router.get("/question-by-topic/{topic_name}", response_model=Question)
async def get_question_by_topic(topic_name: str):
    topic_name = topic_name.strip()
    topic_questions = [q for q in questions_data if q["topic"] == topic_name]
    if not topic_questions:
        raise HTTPException(status_code=404, detail=f"No questions for topic {topic_name}")

    unasked = [q for q in topic_questions if q["id"] not in asked_questions_by_topic[topic_name]]
    if not unasked:
        asked_questions_by_topic[topic_name].clear()
        unasked = topic_questions

    chosen = random.choice(unasked)
    asked_questions_by_topic[topic_name].add(chosen["id"])
    return chosen

@router.get("/diagram-question", response_model=Question)
async def get_diagram_question():
    # Filter questions that have an image
    logger.info("Attempting to retrieve a diagram question.")
    diagram_questions = [q for q in questions_data if q.get("images")]

    if not diagram_questions:
        logger.warning("No diagram questions were found in the dataset.")
        raise HTTPException(status_code=404, detail="No diagram questions found")

    logger.info(f"Found {len(diagram_questions)} diagram questions. Selecting one at random.")
    # Pick one randomly
    chosen = random.choice(diagram_questions)
    logger.info(f"Selected diagram question with ID: {chosen['id']}")
    return chosen

@router.get("/question/{question_id}", response_model=Question)
async def get_question(question_id: str):
    for q in questions_data:
        if q["id"] == question_id:
            return q
    raise HTTPException(status_code=404, detail="Question not found")

current_topic_index = -1

@router.get("/random-question", response_model=Question)
async def get_random_question_in_cycle():
    global current_topic_index
    current_topic_index = (current_topic_index + 1) % len(TOPIC_CYCLE_ORDER)
    next_topic = TOPIC_CYCLE_ORDER[current_topic_index]

    logger.info(f"Next topic: {next_topic}")
    all_for_topic = [q for q in questions_data if q["topic"] == next_topic]
    unasked = [q for q in all_for_topic if q["id"] not in asked_questions_by_topic[next_topic]]

    if not unasked:
        asked_questions_by_topic[next_topic].clear()
        unasked = all_for_topic

    if not unasked:
        raise HTTPException(status_code=404, detail=f"No questions for {next_topic}")

    chosen = random.choice(unasked)
    asked_questions_by_topic[next_topic].add(chosen["id"])
    return chosen

@router.get("/caka", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("caka.html", {"request": request})