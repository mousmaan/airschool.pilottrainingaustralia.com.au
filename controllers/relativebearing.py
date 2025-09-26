import random
from fastapi import APIRouter, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="templates")

def generate_1_mark_question():
    # Generate heading and relative bearing: 010 to 360, divisible by 5
    heading = random.randrange(10, 361, 5)
    rb = random.randrange(10, 361, 5)
    
    question_type = random.choice(['to_station', 'from_station'])
    
    intermediate_to = heading + rb
    track_to = intermediate_to % 360
    
    if question_type == 'to_station':
        question = f"Given Heading {heading:03d} and Relative Bearing {rb:03d}. What is the bearing TO the station? (Nil wind conditions)"
        answer = f"{track_to:03d}"
        
        solution = f"""
        Parameters: Heading: {heading:03d}, RB: {rb:03d}
        Formula: Heading + RB = Track TO the station
        Substitution: {heading:03d} + {rb:03d} = {intermediate_to}
        {'Subtract 360: ' + str(intermediate_to) + ' - 360 = ' + str(track_to) if intermediate_to >= 360 else ''}
        Answer = {track_to:03d} TO the station
        """
    else:
        question = f"Given Heading {heading:03d} and Relative Bearing {rb:03d}. What is the bearing FROM the station? (Nil wind conditions)"
        intermediate_from = track_to - 180
        track_from = intermediate_from % 360
        answer = f"{track_from:03d}"
        
        solution = {
            "parameters": f"Heading: {heading:03d}, RB: {rb:03d}",
            "formula": "Heading + RB = Track TO the station",
            "calculation": (
                f"{heading:03d} + {rb:03d} = {intermediate_to}\n"
                + (f"Subtract 360: {intermediate_to} - 360 = {track_to}\n" if intermediate_to >= 360 else "")
                + f"Track TO = {track_to:03d}\n"
                + f"Track FROM = {track_to:03d} - 180 = {intermediate_from}\n"
                + (f"Add 360: {intermediate_from} + 360 = {track_from}\n" if intermediate_from < 0 else "")
                + f"Track FROM = {track_from:03d}"
            ),
            "final_answer": f"Answer = {track_from:03d} FROM the station"
        }
    
    return {
        'question': question,
        'answer': answer,
        'solution': solution,
        'marks': 1
    }

def normalize_bearing(bearing):
    bearing = bearing % 360
    if bearing == 0:
        bearing = 360
    return bearing

def generate_2_mark_relative_bearing_question():
    # Generate heading and relative bearing: 010 to 360, divisible by 5
    hdg = random.randrange(10, 361, 5)
    rel_brg = random.randrange(10, 361, 5)
    
    # Generate variation: 1°E to 10°E or 1°W to 10°W
    variation_magnitude = random.randint(1, 10)
    variation_direction = random.choice(['E', 'W'])
    variation = f"{variation_magnitude}°{variation_direction}"
    
    # Convert variation string to signed integer
    var = variation_magnitude if variation_direction == 'E' else -variation_magnitude
    
    # Track TO station (Magnetic)
    intermediate_to = hdg + rel_brg
    track_to = normalize_bearing(intermediate_to)
    
    # Track FROM station (Magnetic)
    intermediate_from = track_to - 180
    track_from = normalize_bearing(intermediate_from)
    
    question_type = random.choice(['to_ndb', 'from_ndb'])
    
    if question_type == 'to_ndb':
        question = f"An aircraft is heading {hdg:03d}°M with variation of {variation}. What is the bearing TO the NDB if the relative bearing to the NDB is {rel_brg:03d}°R?"
        correct_track = track_to
        wrong_c_track = track_from
        feedback_wrong_c = "This option is incorrect, you most likely used Track FROM the NDB instead of Track TO"
        final_answer_text = f"Bearing TO NDB = {track_to:03d}°M"
    else:
        question = f"An aircraft is heading {hdg:03d}°M with variation of {variation}. What is the bearing FROM the NDB if the relative bearing to the NDB is {rel_brg:03d}°R?"
        correct_track = track_from
        wrong_c_track = track_to
        feedback_wrong_c = "This option is incorrect, you most likely used Track TO the NDB instead of Track FROM"
        final_answer_text = f"Bearing FROM NDB = {track_from:03d}°M"
    
    correct_option = f"{correct_track:03d}°M"
    
    # Wrong option B: Track TO with variation (applying variation incorrectly)
    wrong_b_track = normalize_bearing(track_to + var)
    wrong_b = f"{wrong_b_track:03d}°M"
    
    # Wrong option C: The opposite track (TO if asking FROM, or FROM if asking TO)
    wrong_c = f"{wrong_c_track:03d}°M"
    
    # Wrong option D: Random ±60° from correct
    wrong_d_track = normalize_bearing(correct_track + random.choice([-60, 60]))
    wrong_d = f"{wrong_d_track:03d}°M"
    
    # Assemble options (shuffled)
    options = [correct_option, wrong_b, wrong_c, wrong_d]
    random.shuffle(options)
    
    # Feedback mapping
    feedback = {
        correct_option: "Good job!",
        wrong_b: "This option is incorrect, you most likely accounted for Magnetic variation",
        wrong_c: feedback_wrong_c,
        wrong_d: "This option is incorrect."
    }
    
    # Full worked-out solution
    calculation = (
        f"{hdg:03d} + {rel_brg:03d} = {intermediate_to}\n"
        + (f"Subtract 360: {intermediate_to} - 360 = {track_to}\n" if intermediate_to >= 360 else "")
        + f"Track TO = {track_to:03d}\n"
    )
    if question_type == 'from_ndb':
        calculation += (
            f"Track FROM = {track_to:03d} - 180 = {intermediate_from}\n"
            + (f"Add 360: {intermediate_from} + 360 = {track_from}\n" if intermediate_from < 0 else "")
            + f"Track FROM = {track_from:03d}"
        )
    
    solution = {
        "parameters": f"Heading: {hdg:03d}, Variation: {variation}, RB: {rel_brg:03d}°R",
        "formula": "Heading + RB = Track TO the NDB",
        "calculation": calculation,
        "final_answer": final_answer_text
    }
    
    return {
        "question": question,
        "options": options,
        "answer": correct_option,
        "marks": 2,
        "feedback": {opt: feedback[opt] for opt in options},
        "solution": solution
    }

# Route to render the HTML page
@router.get('/Relative_bearing/page', response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse('Relative_bearing.html', {"request": request})

# Route to generate JSON questions
@router.get('/Relative_bearing', response_class=JSONResponse)
async def generate_question(marks: int = Query(default=1, ge=1, le=2)):
    if marks == 1:
        question_data = generate_1_mark_question()
    else:
        question_data = generate_2_mark_relative_bearing_question()
    return question_data

@router.post('/check_answer', response_class=JSONResponse)
async def check_answer(request: Request):
    data = await request.json()
    user_answer = data.get('answer', '').strip().upper().replace('°', '').replace(' ', '')
    correct_answer = data.get('correct_answer', '').strip().upper().replace('°', '').replace(' ', '')
    
    # Normalize to three digits
    if user_answer.isdigit() and len(user_answer) < 3:
        user_answer = user_answer.zfill(3)
    if correct_answer.isdigit() and len(correct_answer) < 3:
        correct_answer = correct_answer.zfill(3)
    
    is_correct = user_answer == correct_answer
    return {
        'is_correct': is_correct,
        'correct_answer': correct_answer
    }