from fastapi import HTTPException, Request, APIRouter
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import json
import random
import os


theo_lat_long_router = APIRouter()

# Setup Jinja2 templates with correct path to templates folder
current_dir = os.path.dirname(__file__)
templates_dir = os.path.join(current_dir, "..", "templates")
templates = Jinja2Templates(directory=templates_dir)

# Global variable to store questions
questions_data = []


def lat_long_load_questions():
    """Load questions from theo_lat_long_data.txt file in data folder"""
    try:
        # Get the directory where this controller file is located
        current_dir = os.path.dirname(__file__)
        # Navigate up one level to project root, then into data folder
        file_path = os.path.join(current_dir, "..", "data", "theo_lat_long_data.txt")
        
        with open(file_path, "r", encoding='utf-8') as file:
            data = json.load(file)
        return data
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return []
    except json.JSONDecodeError:
        print("Error decoding JSON file")
        return []


def lat_long_get_random_question():
    """Get a random question from loaded data"""
    questions = lat_long_load_questions()
    
    if not questions:
        return None
    
    return random.choice(questions)


@theo_lat_long_router.get("/lat_long", response_class=HTMLResponse)
async def lat_long_serve_homepage(request: Request):
    """Serve the main HTML page using Jinja2 templates"""
    try:
        return templates.TemplateResponse("theo_lat_long.html", {"request": request})
    except Exception as e:
        print(f"Template error: {e}")
        print(f"Looking for template in: {templates_dir}")
        raise HTTPException(status_code=500, detail=f"Template not found: {str(e)}")


@theo_lat_long_router.get("/lat-long/question")
async def lat_long_get_question():
    """Internal API to get a random question for frontend"""
    question = lat_long_get_random_question()
    if not question:
        raise HTTPException(status_code=404, detail="No questions available")
    
    return {
        "question": question.get("question", ""),
        "options": question.get("options", {}),
        "correct_answer": question.get("correct_answer", ""),
        "correct_answer_text": question.get("options", {}).get(question.get("correct_answer", ""), ""),
        "brief_solution": question.get("brief_solution", ""),
        "detailed_solution": question.get("detailed_solution", "")
    }

@theo_lat_long_router.post("/lat-long/submit")
async def lat_long_submit_answer(data: dict):
    """Internal API to check answer and return result"""
    user_answer = data.get("answer", "").lower()
    question_data = data.get("question_data", {})
    correct_answer = question_data.get("correct_answer", "").lower()
    correct_answer_text = question_data.get("options", {}).get(correct_answer.upper(), "")
    
    is_correct = user_answer == correct_answer
    
    return {
        "is_correct": is_correct,
        "correct_answer": correct_answer,
        "correct_answer_display": f"Correct Option: {correct_answer.upper()}. {correct_answer_text}",
        "brief_solution": question_data.get("brief_solution", ""),
        "detailed_solution": question_data.get("detailed_solution", "")
    }

@theo_lat_long_router.get("/api/lat-long/generate_questions")
async def lat_long_external_api():
    """External API endpoint that returns JSON format for external tools"""
    question = lat_long_get_random_question()
    if not question:
        raise HTTPException(status_code=404, detail="No questions available")
    
    correct_answer_key = question.get("correct_answer", "")
    correct_answer_text = question.get("options", {}).get(correct_answer_key, "")
    
    return {
        "question": question.get("question", ""),
        "correct_answer": correct_answer_key,
        "correct_answer_display": f"Correct Option: {correct_answer_key.upper()}. {correct_answer_text}",
        "brief_solution": question.get("brief_solution", ""),
        "detailed_solution": question.get("detailed_solution", ""),
        "options": question.get("options", {})
    }
