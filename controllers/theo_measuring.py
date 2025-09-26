from fastapi import Request, HTTPException,APIRouter
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import json
import os
import random

theo_measuring_router = APIRouter()
templates = Jinja2Templates(directory="templates")

class AnswerSubmission(BaseModel):
    question_id: int
    selected_answer: str

def measuring_load_questions():
    """Load questions from theo_measuring_data.txt file"""
    try:
        # Get the directory where this controller file is located
        current_dir = os.path.dirname(__file__)
        # File is in the same directory as main.py
        file_path = os.path.join(current_dir,"..", "data", "theo_measuring_data.txt")
        
        with open(file_path, "r", encoding='utf-8') as file:
            data = json.load(file)
        return data
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return []
    except json.JSONDecodeError:
        print("Error decoding JSON file")
        return []

current_questions = {}

def measuring_get_random_question():
    """Get a random question from the loaded questions"""
    questions = measuring_load_questions()
    if questions:
        question = random.choice(questions)
        question_id = random.randint(1000, 9999)
        question['question_id'] = question_id
        
        # Store the complete question data
        current_questions[question_id] = question
        
        return question
    return None

def measuring_validate_answer(question_id: int, selected_answer: str):
    """Validate the selected answer"""
    if question_id in current_questions:
        question = current_questions[question_id]
        is_correct = selected_answer == question['correct_answer']
        
        # Clean up after validation
        del current_questions[question_id]
        
        return {
            'correct': is_correct,
            'correct_answer': question['correct_answer'],
            'brief_solution': question['brief_solution'],
            'detailed_solution': question['detailed_solution']
        }
    return None


@theo_measuring_router.get("/measuring", response_class=HTMLResponse)
async def measuring_home(request: Request):
    """Serve the main HTML page"""
    return templates.TemplateResponse("theo_measuring.html", {"request": request})

@theo_measuring_router.get("/measuring/api/generate_question")
async def measuring_api_generate_question():
    """
    External API endpoint - returns complete question data in JSON format
    Includes: question, options, correct_answer, brief_solution, detailed_solution
    """
    questions = measuring_load_questions()
    if questions:
        random_question = random.choice(questions)
        return {
            "question": random_question["question"],
            "options": random_question["options"],
            "correct_answer": random_question["correct_answer"],
            "brief_solution": random_question["brief_solution"],
            "detailed_solution": random_question["detailed_solution"]
        }
    raise HTTPException(status_code=404, detail="No questions available")

@theo_measuring_router.get("/measuring/question")
async def measuring_get_question():
    """Internal API to get a random question for frontend"""
    question = measuring_get_random_question()
    if question:
        return {
            "question_id": question["question_id"],
            "question": question["question"],
            "options": question["options"]
        }
    raise HTTPException(status_code=404, detail="No questions available")

@theo_measuring_router.post("/measuring/submit")
async def measuring_submit_answer(submission: AnswerSubmission):
    """Internal API to validate answer and return result"""
    result = measuring_validate_answer(submission.question_id, submission.selected_answer)
    if result:
        return result
    raise HTTPException(status_code=404, detail="Unable to validate answer")

