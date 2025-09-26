from fastapi import FastAPI, HTTPException, Request, APIRouter
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import json
import os
import random

theo_time_router = APIRouter()

# Set up templates
templates = Jinja2Templates(directory="templates")

# Pydantic models for request/response
class AnswerSubmission(BaseModel):
    question_id: int
    selected_answer: str

class QuestionResponse(BaseModel):
    question: str
    options: dict
    correct_answer: str
    brief_solution: str
    detailed_solution: str

def theo_time_load_questions():
    """Load questions from theo_time_data.txt file"""
    try:
        # Get the directory where this controller file is located
        current_dir = os.path.dirname(__file__)
        # File is in the same directory as main.py
        file_path = os.path.join(current_dir, "..", "data", "theo_time_data.txt")
        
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

def theo_time_get_random_question():
    """Get a random question from the loaded questions and store it"""
    questions = theo_time_load_questions()
    if questions:
        question = random.choice(questions)
        question_id = random.randint(1000, 9999)
        
        # Store the complete question data
        current_questions[question_id] = question.copy()
        
        # Return question data with ID for frontend
        return {
            'question_id': question_id,
            'question': question['question'],
            'options': question['options']
        }
    return None

def theo_time_validate_answer(question_id: int, selected_answer: str):
    """Validate the selected answer using stored question data"""
    if question_id in current_questions:
        question = current_questions[question_id]
        is_correct = selected_answer.upper() == question['correct_answer'].upper()
        
        # Prepare response data
        result = {
            'correct': is_correct,
            'correct_answer': question['correct_answer'],
            'brief_solution': question['brief_solution'],
            'detailed_solution': question['detailed_solution']
        }
        
        # Clean up after validation
        del current_questions[question_id]
        
        return result
    return None

@theo_time_router.get("/theo_time", response_class=HTMLResponse)
async def theo_time_index(request: Request):
    """Render the main page"""
    return templates.TemplateResponse("theo_time.html", {"request": request})

@theo_time_router.get("/theo_time/question")
async def theo_time_get_question():
    """API endpoint to get a random question"""
    try:
        question_data = theo_time_get_random_question()
        if not question_data:
            raise HTTPException(status_code=404, detail="No questions available")
        
        return question_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@theo_time_router.post("/theo_time/submit")
async def theo_time_submit_answer(submission: AnswerSubmission):
    """API endpoint to submit and check answer"""
    try:
        if not submission.selected_answer:
            raise HTTPException(status_code=400, detail="No answer selected")
        
        # Validate using stored question data
        result = theo_time_validate_answer(submission.question_id, submission.selected_answer)
        if result:
            return result
        else:
            raise HTTPException(status_code=404, detail="Question not found or expired")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@theo_time_router.get("/api/theo_time", response_model=QuestionResponse)
async def theo_time_api_endpoint():
    """Single API endpoint for external calls (Postman, etc.) - returns complete question data"""
    try:
        questions = theo_time_load_questions()
        if not questions:
            raise HTTPException(status_code=404, detail="No questions available")
        
        question_data = random.choice(questions)
        
        # Return complete data including solutions for API calls
        response = QuestionResponse(
            question=question_data.get('question', ''),
            options=question_data.get('options', {}),
            correct_answer=question_data.get('correct_answer', ''),
            brief_solution=question_data.get('brief_solution', ''),
            detailed_solution=question_data.get('detailed_solution', '')
        )
        
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
