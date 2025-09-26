from fastapi import FastAPI, Request, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import random
import json
import os


aerodynamic_theory_router = APIRouter()


# Load topics
TOPICS_FILE = "data/topics.json"
with open(TOPICS_FILE, "r") as f:
    topics = json.load(f)

@aerodynamic_theory_router.get("/")
def root():
    return FileResponse("templates/aerodynamics_theory.html")

@aerodynamic_theory_router.get("/api/topics")
def get_topics():
    """Return list of topics"""
    return topics

# ✅✅✅ YEH FUNCTION UPDATE KIYA GAYA HAI ✅✅✅
@aerodynamic_theory_router.get("/api/generate_question/{topic_id}")
def generate_question(topic_id: str):
    """Return random question from given topic"""

    # Step 1: Naye structure ke hisaab se topic dhoondo
    # Saare sub-topics ko ek list mein daalo
    all_sub_topics = []
    for category in topics:
        all_sub_topics.extend(category.get('sub_topics', []))

    # Ab uss list mein se sahi ID wala topic find karo
    topic_info = next((t for t in all_sub_topics if t["id"] == topic_id), None)
    
    if not topic_info:
        return {"error": "Topic (Chapter) not found in topics.json"}

    # Step 2: Question file ka path check karo
    question_file_path = topic_info.get("file")
    if not question_file_path or not os.path.exists(question_file_path):
        return {"error": f"File not found at path: {question_file_path}"}

    # Step 3: Uss file se saare questions load karo
    try:
        with open(question_file_path, "r") as f:
            questions = json.load(f)
    except json.JSONDecodeError:
        return {"error": f"File is empty or not a valid JSON: {question_file_path}"}


    # Step 4: Check karo ki file khaali toh nahi hai
    if not questions:
        return {"error": f"No questions found in file: {question_file_path}"}
        
    question = random.choice(questions)
    
    # Step 5: Frontend ko question ki details bhej do
    return {
        "question": question["question"],
        "topic": question.get("topic"),
        "image": question.get("image"),
        "options": question["options"],
        "correct_answer": question["answer"],
        "brief_solution": question["brief"],
        "detailed_explanation": question["detailed"],
        "detailed_image": question.get("detailed_image")
    }