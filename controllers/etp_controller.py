import random
import math
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

# Initialize APIRouter - Fixed typo
etp_router = APIRouter()

# Configure Jinja2Templates
templates = Jinja2Templates(directory="templates")

# -----------------------------
# Utility: Calculate ETP
# -----------------------------
def calculate_etp(distance: float, gs_return: float, gs_outbound: float) -> tuple[float, float]:
    """
    Calculate Equi-Time Point (ETP).

    Args:
        distance (float): Total distance in nautical miles
        gs_return (float): Ground speed on return leg (knots)
        gs_outbound (float): Ground speed on outbound leg (knots)

    Returns:
        tuple: (ETP distance in nm, time to ETP in minutes)
    """
    if gs_outbound + gs_return == 0:
        return 0.0, 0.0

    # Distance to ETP
    etp_distance = (distance * gs_return) / (gs_outbound + gs_return)

    # Time to ETP in minutes
    time_to_etp = (etp_distance / gs_outbound) * 60 if gs_outbound > 0 else 0.0

    return round(etp_distance, 2), round(time_to_etp, 2)

# -----------------------------
# Utility: Calculate Ground Speed (for 3-marks question)
# -----------------------------
def calculate_ground_speed(course: float, tas: float, wind_dir: float, wind_speed: float) -> float:
    """
    Calculates ground speed given course, true airspeed, wind direction, and wind speed.
    """
    # Convert degrees to radians
    course_rad = math.radians(course)
    wind_dir_rad = math.radians(wind_dir)
    
    # Components of TAS vector
    tas_x = tas * math.sin(course_rad)
    tas_y = tas * math.cos(course_rad)
    
    # Components of Wind vector
    wind_x = wind_speed * math.sin(wind_dir_rad)
    wind_y = wind_speed * math.cos(wind_dir_rad)
    
    # Components of Ground Speed vector
    gs_x = tas_x + wind_x
    gs_y = tas_y + wind_y
    
    # Magnitude of Ground Speed
    gs = math.sqrt(gs_x**2 + gs_y**2)

    return gs

# -----------------------------
# 1 Mark Question Generator (Simple ETP)
# -----------------------------
def generate_marks1_question():
    """
    Generate a simple 1-mark ETP question with no wind or engine considerations.
    """
    # Simple parameters for 1-mark question
    distance = random.randint(100, 300)  # 100-300 nm
    gs_outbound = random.randint(120, 180)  # 120-180 kts
    gs_return = random.randint(120, 180)  # 120-180 kts
    
    # Calculate ETP
    etp_distance, time_to_etp = calculate_etp(distance, gs_return, gs_outbound)
    
    # Generate question text
    question = (
        f"The distance from A to B is {distance} nm. "
        f"Ground speed outbound is {gs_outbound} kts and ground speed return is {gs_return} kts. "
        f"Calculate the ETP distance from A in nautical miles."
    )
    
    # Distractors (common mistakes)
    # Distractor 1: Simple average
    wrong1 = distance / 2
    
    # Distractor 2: Using wrong formula (GS_outbound in numerator)
    wrong2 = (distance * gs_outbound) / (gs_outbound + gs_return)
    
    # Distractor 3: Time-based confusion
    wrong3 = (distance * gs_return) / gs_outbound
    
    # Options
    correct_answer_str = f"{etp_distance:.1f} nm"
    options = {
        "A": correct_answer_str,
        "B": f"{wrong1:.1f} nm",
        "C": f"{wrong2:.1f} nm",
        "D": f"{wrong3:.1f} nm"
    }
    
    # Shuffle options
    shuffled_values = list(options.values())
    random.shuffle(shuffled_values)
    shuffled_dict = {chr(65 + i): opt for i, opt in enumerate(shuffled_values)}
    
    # Find correct option after shuffling
    correct_option = [k for k, v in shuffled_dict.items() if v == correct_answer_str][0]
    
    # Solution explanation
    solution = {
        "formula_distance": "ETP = (Total_distance × GS_return) ÷ (GS_outbound + GS_return)",
        "substitution": f"ETP = ({distance} × {gs_return}) ÷ ({gs_outbound} + {gs_return})",
        "calculation_distance": f"ETP = {etp_distance:.1f} nm"
    }
    
    return {
        'question': question,
        'parameters': {
            'distance': distance,
            'gs_outbound': gs_outbound,
            'gs_return': gs_return,
            'options': shuffled_dict,
            'solution': solution,
        },
        'answer': {
            'correct_option': correct_option,
            'etp_distance': round(etp_distance, 2),
            'time_to_etp': round(time_to_etp, 2),
            'units': {
                'distance': 'nm',
                'time': 'minutes'
            }
        },
        'marks': 1,
        'correct_answer': correct_option  # Added for frontend compatibility
    }

# -----------------------------
# 2 Marks Question Generator
# -----------------------------
def generate_marks2_question():
    tas = random.randint(24, 34) * 5       # 120–170 kts
    tas_single = tas - 30                  # 90–140 kts
    distance = random.randint(17, 40) * 10  # 170–400 nm
    wind_speed = random.randint(2, 10) * 5  # 10–50 kts
    wind_type = random.choice(['headwind', 'tailwind'])
    engine = random.choice(['single', 'normal'])
    asked = random.choice(['distance in nm', 'time in minutes'])
    where = random.choice(['A', 'B'])

    # Wind effects
    if wind_type == 'headwind':
        wind_outbound_effect = -wind_speed
        wind_return_effect = wind_speed
    else:  # tailwind
        wind_outbound_effect = wind_speed
        wind_return_effect = -wind_speed

    # Groundspeeds
    if engine == 'single':
        gs_outbound = tas_single + wind_outbound_effect  # Fixed: use tas_single for single engine
        gs_return = tas_single + wind_return_effect
    else: # normal engine
        gs_outbound = tas + wind_outbound_effect
        gs_return = tas + wind_return_effect

    # Ensure ground speeds are positive
    gs_outbound = max(1.0, gs_outbound)
    gs_return = max(1.0, gs_return)

    # Correct ETP calculation from A
    etp_distance_a, time_to_etp_a = calculate_etp(distance, gs_return, gs_outbound)

    # Adjust ETP if "where" is B
    if where == 'B':
        etp_distance_final = distance - etp_distance_a
        time_to_etp_final = (etp_distance_final / gs_return) * 60 if gs_return > 0 else 0.0
    else: # where == 'A'
        etp_distance_final, time_to_etp_final = etp_distance_a, time_to_etp_a

    # Distractors
    etp_wrong1_val = (distance * gs_outbound) / (gs_outbound + gs_return)
    time_wrong1_val = (etp_wrong1_val / gs_outbound) * 60 if gs_outbound > 0 else 0.0

    gs_outbound_wrong2 = tas_single + wind_outbound_effect
    gs_return_wrong2 = tas_single + wind_return_effect
    gs_outbound_wrong2 = max(1.0, gs_outbound_wrong2)
    gs_return_wrong2 = max(1.0, gs_return_wrong2)
    
    if (gs_outbound_wrong2 + gs_return_wrong2) == 0:
        etp_dist_wrong2_val = 0.0
    else:
        etp_dist_wrong2_val = (distance * gs_return_wrong2) / (gs_outbound_wrong2 + gs_return_wrong2)
    
    time_wrong2_val = (etp_dist_wrong2_val / gs_outbound_wrong2) * 60 if gs_outbound_wrong2 > 0 else 0.0

    # Options
    correct_answer_str = ""

    if asked == 'time in minutes':
        correct_answer_str = f'{round(time_to_etp_final)} min'
        options = {
            "A": correct_answer_str,
            "B": f'{round(time_wrong1_val)} min',
            "C": f'{round(time_wrong2_val)} min',
            "D": f'{round(time_to_etp_final + 10)} min',
        }
    else: # asked == 'distance in nm'
        correct_answer_str = f'{etp_distance_final:.1f} nm'
        options = {
            "A": correct_answer_str,
            "B": f'{etp_wrong1_val:.1f} nm',
            "C": f'{etp_dist_wrong2_val:.1f} nm',
            "D": f'{etp_distance_final + 10:.1f} nm',
        }

    # Shuffle options
    shuffled_values = list(options.values())
    random.shuffle(shuffled_values)
    shuffled_dict = {chr(65 + i): opt for i, opt in enumerate(shuffled_values)}
    
    # Find correct option after shuffling
    correct_option = [k for k, v in shuffled_dict.items() if v == correct_answer_str][0]

    # Question text
    question = (
        f"The distance from A to B is {distance} nm. Normal engine TAS is {tas} kts "
        f"and single engine TAS is {tas_single} kts. The forecast wind is a {wind_type} "
        f"of {wind_speed} kts on the outbound leg. Calculate the ETP from {where}, "
        f"answering to the nearest {asked} for a {engine} engine operation."
    )

    # Solution explanation - Enhanced
    solution = {
        "gs_outbound_calc": f"GS Outbound = {tas_single if engine == 'single' else tas} kts + {wind_outbound_effect} kts (wind) = {gs_outbound:.1f} kts",
        "gs_return_calc": f"GS Return = {tas_single if engine == 'single' else tas} kts + {wind_return_effect} kts (wind) = {gs_return:.1f} kts",
        "formula_distance": "ETP = (Total_distance × GS_return) ÷ (GS_outbound + GS_return)",
        "substitution": f"ETP = ({distance} × {gs_return:.1f}) ÷ ({gs_outbound:.1f} + {gs_return:.1f})",
        "calculation_distance": f"ETP from A = {etp_distance_a:.1f} nm",
    }
    
    if where == 'B':
        solution["etp_from_B"] = f"ETP from B = Total Distance - ETP from A = {distance} - {etp_distance_a:.1f} = {etp_distance_final:.1f} nm"

    if asked == 'time in minutes':
        solution["formula_time"] = "Time = (ETP_distance ÷ GS_outbound) × 60"
        solution["substitution_time"] = f"Time = ({etp_distance_a if where == 'A' else etp_distance_final:.1f} ÷ {gs_outbound:.1f}) × 60"
        solution["calculation_time"] = f"Time = {time_to_etp_final:.1f} minutes"

    return {
        'question': question,
        'parameters': {
            'tas': tas,
            'tas_single': tas_single,
            'distance': distance,
            'wind_speed': wind_speed,
            'wind_type': wind_type,
            'engine_type': engine,
            'asked_for': asked,
            'etp_from_where': where,
            'gs_outbound': round(gs_outbound, 2),
            'gs_return': round(gs_return, 2),
            'options': shuffled_dict,
            'solution': solution,
        },
        'answer': {
            'correct_option': correct_option,
            'etp_distance': round(etp_distance_final, 2),
            'time_to_etp': round(time_to_etp_final, 2),
            'gs_outbound': round(gs_outbound, 2),
            'gs_homebound': round(gs_return, 2),
            'units': {
                'distance': 'nm',
                'time': 'minutes',
                'groundspeed': 'kts'
            }
        },
        'marks': 2,
        'correct_answer': correct_option  # Added for frontend compatibility
    }

# -----------------------------
# 3 Marks Question Generator
# -----------------------------
def generate_marks3_question():
    tas = random.randint(24, 34) * 5
    tas_single = tas - 30
    distance = random.randrange(200, 501, 5)
    course_outbound = random.choice(list(range(90, 121, 5)) + list(range(270, 301, 5)))
    wind_speed = random.randrange(10, 51, 10)
    wind_dir = (course_outbound + random.choice([-30, -20, -10, 10, 20, 30])) % 360

    # Groundspeeds
    gs_outbound = calculate_ground_speed(course_outbound, tas, wind_dir, wind_speed)
    gs_outbound_single_engine = calculate_ground_speed(course_outbound, tas_single, wind_dir, wind_speed)

    home_course = (course_outbound + 180) % 360
    gs_homebound = calculate_ground_speed(home_course, tas, wind_dir, wind_speed)
    gs_homebound_single_engine = calculate_ground_speed(home_course, tas_single, wind_dir, wind_speed)

    # Ensure ground speeds are positive
    gs_outbound = max(1.0, gs_outbound)
    gs_homebound = max(1.0, gs_homebound)
    gs_outbound_single_engine = max(1.0, gs_outbound_single_engine)
    gs_homebound_single_engine = max(1.0, gs_homebound_single_engine)

    # Correct ETP calculation
    etp_distance = (distance * gs_homebound) / (gs_outbound + gs_homebound)
    time_to_etp = (etp_distance / gs_outbound) * 60

    # Distractors
    etp_wrong1_dist = (distance * gs_outbound) / (gs_outbound + gs_homebound)
    time_wrong1 = (etp_wrong1_dist / gs_outbound) * 60

    etp_wrong2_dist = (distance * gs_homebound_single_engine) / (gs_outbound_single_engine + gs_homebound_single_engine)
    time_wrong2 = (etp_wrong2_dist / gs_outbound_single_engine) * 60

    # Question text
    question = (
        f"The distance from A to B is {distance} nm. "
        f"Normal TAS = {tas} kts, SE TAS = {tas_single} kts, "
        f"Outbound course = {course_outbound}°, "
        f"Wind = {wind_dir}°M/{wind_speed} kts. "
        f"Calculate (a) ETP from A in nm, (b) Time from A to ETP in minutes."
    )

    # Options
    correct_answer_str = f'{round(etp_distance)} nm and {round(time_to_etp)} min'
    options = {
        "A": correct_answer_str,
        "B": f'{round(etp_wrong1_dist)} nm and {round(time_wrong1)} min',
        "C": f'{round(etp_wrong2_dist)} nm and {round(time_wrong2)} min',
        "D": f'{round(time_to_etp)} nm and {round(etp_distance)} min',
    }

    shuffled_values = list(options.values())
    random.shuffle(shuffled_values)
    shuffled_dict = {chr(65 + i): opt for i, opt in enumerate(shuffled_values)}
    
    # Find correct option after shuffling
    correct_option = [k for k, v in shuffled_dict.items() if v == correct_answer_str][0]

    # Solution
    solution = {
        "outbound_gs": f"GS Outbound = {gs_outbound:.1f} kts",
        "homebound_gs": f"GS Homebound = {gs_homebound:.1f} kts",
        "formula_distance": "ETP = (Total_distance × GS_return) ÷ (GS_outbound + GS_return)",
        "substitution": f"ETP = ({distance} × {gs_homebound:.1f}) ÷ ({gs_outbound:.1f} + {gs_homebound:.1f})",
        "calculation_distance": f"ETP = {etp_distance:.1f} nm",
        "formula_time": "Time = (ETP ÷ GS_outbound) × 60",
        "substitution_time": f"Time = ({etp_distance:.1f} ÷ {gs_outbound:.1f}) × 60",
        "calculation_time": f"Time = {time_to_etp:.1f} minutes",
    }

    return {
        'question': question,
        'parameters': {
            'tas': tas,
            'tas_single': tas_single,
            'distance': distance,
            'course_outbound': course_outbound,
            'wind_speed': wind_speed,
            'wind_direction': wind_dir,
            'gs_outbound': round(gs_outbound, 2),
            'gs_homebound': round(gs_homebound, 2),
            'options': shuffled_dict,
            'solution': solution,
        },
        'answer': {
            'correct_option': correct_option,
            'etp_distance': round(etp_distance, 2),
            'time_to_etp': round(time_to_etp, 2),
            'gs_outbound': round(gs_outbound, 2),
            'gs_homebound': round(gs_homebound, 2),
            'units': {
                'distance': 'nm',
                'time': 'minutes',
                'groundspeed': 'kts'
            }
        },
        'marks': 3,
        'correct_answer': correct_option  # Added for frontend compatibility
    }

# -----------------------------
# Routes
# -----------------------------

@etp_router.get('/question', response_class=HTMLResponse)
async def display_etp_question(request: Request):
    return templates.TemplateResponse('question.html', {'request': request})

@etp_router.post('/api/question', response_class=JSONResponse)
async def get_etp_question_api(request: Request):
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    if not data or 'marks' not in data:
        raise HTTPException(
            status_code=400,
            detail='Missing "marks" parameter. Example: {"marks": 1}, {"marks": 2}, or {"marks": 3}'
        )

    marks = data['marks']
    if marks == 1:
        question_data = generate_marks1_question()
        return JSONResponse({
            'status': 'success', 
            'question_type': '1 mark', 
            'data': question_data,
            'correct_answer': question_data['correct_answer']  # Extract for frontend
        })
    elif marks == 2:
        question_data = generate_marks2_question()
        return JSONResponse({
            'status': 'success', 
            'question_type': '2 marks', 
            'data': question_data,
            'correct_answer': question_data['correct_answer']  # Extract for frontend
        })
    elif marks == 3:
        question_data = generate_marks3_question()
        return JSONResponse({
            'status': 'success', 
            'question_type': '3 marks', 
            'data': question_data,
            'correct_answer': question_data['correct_answer']  # Extract for frontend
        })
    else:
        raise HTTPException(status_code=400, detail='Only 1, 2, and 3 marks questions are supported.')

@etp_router.get('/api/question/marks1', response_class=JSONResponse)
async def get_marks1_question_api():
    return JSONResponse(generate_marks1_question())

@etp_router.get('/api/question/marks2', response_class=JSONResponse)
async def get_marks2_question_api():
    return JSONResponse(generate_marks2_question())

@etp_router.get('/api/question/marks3', response_class=JSONResponse)
async def get_marks3_question_api():
    return JSONResponse(generate_marks3_question())

@etp_router.get('/etp_question_page', response_class=HTMLResponse)
async def etp_index(request: Request):
    return templates.TemplateResponse('question.html', {'request': request})