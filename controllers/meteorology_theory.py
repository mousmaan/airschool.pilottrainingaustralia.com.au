import json
import random
from fastapi import Request, APIRouter
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates


meteorology_theory_router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Topic configuration
TOPICS = {
    "topic1": {
        "name": "Topic 1 - Large Scale Processes",
        "file": "data/theo_large_scale_data.txt"
    }
}


def load_questions(topic_id):
    """Load questions for specific topic"""
    try:
        if topic_id not in TOPICS:
            return []
        
        file_path = TOPICS[topic_id]["file"]
        with open(file_path, "r", encoding='utf-8') as file:
            data = json.load(file)
        return data
    except Exception as e:
        print(f"Error loading {topic_id}: {e}")
        return []


# Global storage
current_questions = {}


@meteorology_theory_router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("meteorology_theory.html", {
        "request": request,
        "topics": TOPICS
    })


@meteorology_theory_router.get("/question/{topic_id}")
async def generate_question(topic_id: str):
    """Generate question for specific topic"""
    questions_data = load_questions(topic_id)
    
    if not questions_data:
        return JSONResponse(content={"error": "No questions available"}, status_code=404)
    
    question = random.choice(questions_data)
    question_id = f"q_{random.randint(1000, 9999)}"
    
    # Store complete question data
    current_questions[question_id] = question
    
    # Return question data
    response_data = {
        "question_id": question_id,
        "topic_name": TOPICS[topic_id]["name"],
        "question": question["question"],
        "options": question["options"]
    }
    
    # Add syllabus_key only if it exists in the question data
    if "syllabus_key" in question and question["syllabus_key"]:
        response_data["syllabus_key"] = question["syllabus_key"]
    
    # Add image only if it exists in the question data
    if "image" in question and question["image"]:
        response_data["image"] = question["image"]
    
    return JSONResponse(content=response_data)


@meteorology_theory_router.post("/submit")
async def submit_answer(data: dict):
    """Submit answer for any topic"""
    question_id = data.get("question_id")
    selected_answer = data.get("selected_answer")
    
    if question_id not in current_questions:
        return JSONResponse(content={"error": "Question not found"}, status_code=404)
    
    question = current_questions[question_id]
    correct_answer = question["correct_answer"]
    is_correct = selected_answer == correct_answer
    
    response_data = {
        "correct": is_correct,
        "correct_answer": correct_answer.upper(),
        "brief_explanation": question["brief_solution"],
        "detailed_explanation": question["detailed_solution"]
    }
    
    # Add syllabus_key only if it exists in the question data
    if "syllabus_key" in question and question["syllabus_key"]:
        response_data["syllabus_key"] = question["syllabus_key"]
    
    return JSONResponse(content=response_data)


@meteorology_theory_router.get("/api/question/{topic_id}")
async def api_generate_question(topic_id: str):
    """Available Topic Ids: topic1"""
    questions_data = load_questions(topic_id)
    if not questions_data:
        return JSONResponse(content={"error": "No questions available"}, status_code=404)
    
    question = random.choice(questions_data)
    
    # Create response with conditional syllabus_key
    response_data = dict(question)  # Copy all question data
    
    # Only include syllabus_key if it exists and has a value
    if "syllabus_key" not in question or not question["syllabus_key"]:
        response_data.pop("syllabus_key", None)  # Remove if exists but empty
    
    return JSONResponse(content=response_data)
