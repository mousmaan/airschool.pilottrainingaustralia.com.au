import json
import os
import random
from fastapi import Request, APIRouter
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

theo_enroute_router = APIRouter()
templates = Jinja2Templates(directory="templates")
# Mount static files for images - ADD THIS LINE
theo_enroute_router.mount("/static", StaticFiles(directory="static"), name="static")

def enroute_theo_load_questions():
    """Load questions from theo_enroute_data.txt file"""
    try:
        # Get the directory where this controller file is located
        current_dir = os.path.dirname(__file__)
        # File is in the same directory as main.py
        file_path = os.path.join(current_dir,"..", "data", "theo_enroute_data.txt")
        
        with open(file_path, "r", encoding='utf-8') as file:
            data = json.load(file)
        return data
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return []
    except json.JSONDecodeError:
        print("Error decoding JSON file")
        return []

# Global dictionary to store current questions with their complete data
current_questions = {}

# Load questions on startup
questions_data = enroute_theo_load_questions()

@theo_enroute_router.get("/enroute", response_class=HTMLResponse)
async def enroute_home(request: Request):
    return templates.TemplateResponse("theo_enroute.html", {"request": request})

@theo_enroute_router.get("/enroute/question")
async def enroute_generate_question():
    """Generate a random question for frontend display"""
    if not questions_data:
        return JSONResponse(content={"error": "No questions available"}, status_code=404)
    
    # Select random question
    question = random.choice(questions_data)
    question_id = f"q_{random.randint(1000, 9999)}"
    
    # Store complete question data
    current_questions[question_id] = question
    
    # Return question data for frontend
    response_data = {
        "question_id": question_id,
        "question": question["question"],
        "options": question["options"]
    }
    
    # Add image if present
    if "image" in question:
        response_data["image"] = question["image"]
    
    return JSONResponse(content=response_data)

@theo_enroute_router.post("/enroute/submit")
async def enroute_submit_answer(data: dict):
    """Submit answer and get feedback"""
    question_id = data.get("question_id")
    selected_answer = data.get("selected_answer")
    
    if question_id not in current_questions:
        return JSONResponse(content={"error": "Question not found"}, status_code=404)
    
    question = current_questions[question_id]
    correct_answer = question["correct_answer"]
    is_correct = selected_answer == correct_answer
    
    return JSONResponse(content={
        "correct": is_correct,
        "correct_answer": correct_answer.upper(),
        "brief_explanation": question["brief_solution"],
        "detailed_explanation": question["detailed_solution"]
    })

@theo_enroute_router.get("/api/generate_question")
async def enroute_api_generate_question():
    """API endpoint for external tools (Postman) - returns only JSON question data"""
    if not questions_data:
        return JSONResponse(content={"error": "No questions available"}, status_code=404)
    
    question = random.choice(questions_data)
    return JSONResponse(content=question)

