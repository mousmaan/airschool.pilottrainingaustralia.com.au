# ---------------------- app.py ----------------------
from fastapi import FastAPI, APIRouter, Request, Body, Form, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Dict, List, Optional, Union
import random
import os, ast

# FastAPI app and router setup
app = FastAPI()
density_router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Pydantic models for request validation
class QuestionRequest(BaseModel):
    marks: str
    question_type: str

class AnswerCheckRequest(BaseModel):
    type: Optional[str] = None
    category: Optional[str] = None
    user_answer: Union[str, int]
    correct_answer: Optional[Union[str, int]] = None
    correct_answers: Optional[List[Union[str, int]]] = None
    elev: Optional[int] = None
    qnh: Optional[int] = None
    params: Optional[Dict] = None
    selected_label: Optional[str] = None


def load_airport_data(filepath=None):
    if filepath is None:
        # Get the controller directory (__file__ will be in controller folder)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Go up one level to project directory
        project_dir = os.path.dirname(script_dir)
        # Form path to data/density_data.txt
        filepath = os.path.join(project_dir, "data", "density_data.txt")
    
    with open(filepath, "r") as f:
        content = f.read()
    return ast.literal_eval(content)

AIRPORT_DATA = load_airport_data()

# ---------------------- Helpers ----------------------
def round10(x): 
    return int(10 * round(x / 10.0))

# ---------------------- PRESSURE ALTITUDE (1 mark) ----------------------
TEMPLATES_PRESSURE_1MARK = [
    "Calculate the pressure height for an aerodrome with a strip elevation of {elevation} ft when the QNH is {qnh} hPa (1 hPa = 30 ft). Round your final answer to the nearest 10 ft.",
    "An airfield's elevation is {elevation} ft and the QNH at the time is {qnh} hPa. What is the pressure altitude? (Use 1 hPa = 30 ft and round to the nearest 10 ft).",
    "The strip elevation is {elevation} feet. If the QNH reported is {qnh} hPa, determine the pressure altitude to the nearest 10 ft (1 hPa = 30 ft).",
    "What is the pressure altitude if the runway elevation is {elevation} ft and local QNH is {qnh} hPa? (Use 1 hPa = 30 ft and round to the nearest 10 ft).",
    "Compute the pressure height for a location where the elevation is {elevation} ft and the QNH is {qnh} hPa. Assume 1 hPa = 30 ft and round to the nearest 10 ft."
]

def generate_pressure_params():
    elevation = random.choice(range(100, 3001, 10))   # divisible by 10
    qnh = random.choice(range(980, 1041, 1))          # 980--1040 hPa
    return elevation, qnh

def calculate_pressure_height(elevation, qnh):
    raw = elevation + (1013 - qnh) * 30
    rounded = round10(raw)  # nearest 10
    return rounded, raw

def generate_pressure_mcq(correct_answer, raw_answer, elevation, qnh):
    # Wrong sign mistake
    wrong_add_sub = elevation - (1013 - qnh) * 30
    wrong_add_sub = round10(wrong_add_sub)

    # Just elevation
    elevation_only = round10(elevation)

    # Random distraction near correct (always ending 0)
    random_wrong = correct_answer + random.choice([-20, -10, 10, 20])
    random_wrong = round10(random_wrong)

    options = [correct_answer, wrong_add_sub, elevation_only, random_wrong]
    options = list(dict.fromkeys(options))  # ensure unique
    while len(options) < 4:
        extra = correct_answer + random.choice([-30, 30])
        extra = round10(extra)
        if extra not in options:
            options.append(extra)

    random.shuffle(options)
    return options

def get_pressure_altitude_question():
    elevation, qnh = generate_pressure_params()
    correct, raw_answer = calculate_pressure_height(elevation, qnh)
    text = random.choice(TEMPLATES_PRESSURE_1MARK).format(elevation=elevation, qnh=qnh)
    display_type = random.choice(['mcq', 'typein'])

    options = []
    option_meanings = {}
    
    if display_type == 'mcq':
        # Generate the actual option values
        wrong_add_sub = elevation - (1013 - qnh) * 30
        wrong_add_sub = round10(wrong_add_sub)
        elevation_only = round10(elevation)
        random_wrong = correct + random.choice([-20, -10, 10, 20])
        random_wrong = round10(random_wrong)

        options = [correct, wrong_add_sub, elevation_only, random_wrong]
        options = list(dict.fromkeys(options))  # ensure unique
        while len(options) < 4:
            extra = correct + random.choice([-30, 30])
            extra = round10(extra)
            if extra not in options:
                options.append(extra)

        # Create meaning-based mappings
        option_meanings = {
            correct: "correct",
            wrong_add_sub: "wrong_sign", 
            elevation_only: "elev_only",
        }
        # Any remaining options get "random" meaning
        for opt in options:
            if opt not in option_meanings:
                option_meanings[opt] = "random"

        random.shuffle(options)

    feedback_map = {
        "correct": "Good job!",
        "wrong_sign": "This option is incorrect, you most likely subtracted/added incorrectly from QNE",
        "elev_only": "This option is incorrect, you most likely did not account for change in QNH",
        "random": "This option is incorrect."
    }

    return {
        'marks': 1,
        'label': '1 Mark -- Pressure Altitude',
        'category': 'pressure',
        'question': text,
        'type': display_type,
        'options': options,
        'correct': correct,
        'raw_answer': int(raw_answer),
        'elev': elevation,
        'qnh': qnh,
        'option_meanings': option_meanings,
        'feedback_options': feedback_map,
        'solution': {
            'params': {
                'QNH': qnh,
                'Elevation': elevation,
                'QNE': 1013
            },
            'formula': "PA = Elevation + (1013 - QNH) × 30",
            'substitution': f"PA = {elevation} + (1013 - {qnh}) × 30",
            'answer': f"{correct} ft"
        }
    }

# ---------------------- DENSITY ALTITUDE (1 mark) ----------------------
# ISA Deviation templates (3)
ISA_DEV_TEMPLATES = [
    "What is the ISA deviation when the pressure height is {pressure_height} ft with an outside air temperature of {oat:+d} °C? (1° = 120 ft, round to the nearest 10 ft).",
    "Compute the ISA deviation where the pressure height is {pressure_height} ft and the outside air temperature (OAT) is {oat:+d} °C. (1° = 120 ft, round to the nearest 10 ft).",
    "Calculate the ISA deviation if the pressure altitude is {pressure_height} ft and the OAT is {oat:+d} °C. (1° = 120 ft, round to the nearest 10 ft)."
]

# Density Altitude templates (3)
DENSITY_ALT_TEMPLATES = [
    "Given the pressure altitude of {pressure_height} ft and OAT of {oat:+d} °C at an aerodrome, calculate the Density Altitude (1 hPa = 30 ft, 1° = 120 ft). Round to the nearest 10 ft.",
    "Calculate the Density Altitude for an aerodrome with pressure altitude {pressure_height} ft and OAT {oat:+d} °C. (1 hPa = 30 ft, 1° = 120 ft, round to the nearest 10 ft).",
    "Determine the Density Altitude when the pressure height is {pressure_height} ft and the outside air temperature is {oat:+d} °C. (1 hPa = 30 ft, 1° = 120 ft, round to the nearest 10 ft)."
]

def generate_density_question_params():
    # Pressure height max 9500ft, divisible by 10
    pressure_height = random.choice(range(500, 9501, 10))
    # OAT range -20 to +40
    oat = random.choice(range(-20, 41))
    return pressure_height, oat

def calculate_isa_deviation(pressure_height, oat):
    thousands = pressure_height / 1000
    isa_temp = 15 - 2 * thousands
    isa_dev = oat - isa_temp
    return isa_temp, isa_dev

def calculate_density_altitude(pressure_height, oat):
    isa_temp, isa_dev = calculate_isa_deviation(pressure_height, oat)
    temp_correction = isa_dev * 120
    density_altitude_raw = pressure_height + temp_correction
    # Round to nearest 10 for display
    density_altitude_rounded = round10(density_altitude_raw)
    return density_altitude_raw, density_altitude_rounded, isa_temp, isa_dev, temp_correction

def generate_isa_dev_mcq(correct_answer, isa_temp, oat):
    option_b = int(round(isa_temp))
    option_c = int(round(oat - isa_temp)) if random.choice([True, False]) else int(round(-abs(oat + isa_temp)))
    option_d = oat

    # Build raw options
    options = [correct_answer, option_b, option_c, option_d]
    # Remove duplicates so correct answer doesn't get replaced
    unique_options = []
    for opt in options:
        if opt not in unique_options:
            unique_options.append(opt)
    # Ensure at least 4 options
    while len(unique_options) < 4:
        extra = correct_answer + random.choice([-5, -4, -3, -2, 2, 3, 4, 5])
        if extra not in unique_options:
            unique_options.append(extra)

    # Now build option_meanings
    option_meanings = {}
    for opt in unique_options:
        if opt == correct_answer:
            option_meanings[opt] = "correct"
        elif opt == option_b:
            option_meanings[opt] = "isa_temp"
        elif opt == option_c:
            option_meanings[opt] = "wrong_diff"
        elif opt == option_d:
            option_meanings[opt] = "just_oat"
        else:
            option_meanings[opt] = "random"

    random.shuffle(unique_options)
    return unique_options, option_meanings

def generate_density_alt_mcq(correct_answer, pressure_height, oat, isa_dev):
    # Option B: +/- error (wrong sign on temperature correction)
    wrong_sign_correction = -isa_dev * 120
    option_b = round10(pressure_height + wrong_sign_correction)
    
    # Option C: Did not account for ISA (student did OAT × 120ft + PA)
    option_c = round10(pressure_height + (oat * 120))
    
    # Option D: Random number +/- 100ft from correct answer
    option_d = correct_answer + random.choice([-100, -90, -80, -70, -60, -50, 50, 60, 70, 80, 90, 100])
    option_d = round10(option_d)
    
    options = [correct_answer, option_b, option_c, option_d]
    
    # Ensure all options end in 0 and are unique
    options = [round10(opt) for opt in options]
    options = list(dict.fromkeys(options))
    
    while len(options) < 4:
        random_option = correct_answer + random.choice([-110, -40, 40, 110])
        random_option = round10(random_option)
        if random_option not in options:
            options.append(random_option)
    
    # Store the meaning of each position before shuffling
    option_meanings = {
        correct_answer: "correct",
        option_b: "wrong_sign",
        option_c: "no_isa",
        option_d: "random_wrong"
    }
    
    random.shuffle(options)
    return options, option_meanings

def get_density_altitude_question():
    ph, oat = generate_density_question_params()
    
    # Randomly choose between ISA Deviation or Density Altitude question
    question_subtype = random.choice(['isa_dev', 'density_alt'])
    
    if question_subtype == 'isa_dev':
        isa_temp, isa_dev = calculate_isa_deviation(ph, oat)
        correct = int(round(isa_dev))
        
        text = random.choice(ISA_DEV_TEMPLATES).format(pressure_height=ph, oat=oat)
        display_type = random.choice(['mcq', 'typein'])
        
        if display_type == 'mcq':
            options, option_meanings = generate_isa_dev_mcq(correct, isa_temp, oat)
        else:
            options = []
            option_meanings = {}
        
        # Format options with °C and signs
        if display_type == 'mcq':
            formatted_options = []
            for opt in options:
                if opt >= 0:
                    formatted_options.append(f"+{opt}°C")
                else:
                    formatted_options.append(f"{opt}°C")
            options = formatted_options
        
        feedback_map = {
            "correct": "Good job!",
            "isa_temp": "This option is incorrect, you most likely calculated what ISA should be, rather than the ISA DEV",
            "wrong_diff": "This option is incorrect, you most likely did not look at the difference between the two temperatures (ISA and ISA DEV)",
            "just_oat": "This option is incorrect. You most likely did not account for the difference in temperature from ISA."
        }
        
        solution = {
            "params": {
                "PA": f"{ph} ft",
                "OAT": f"{oat:+d}°C"
            },
            "steps": [
                f"1. ISA Temp Formula: 15 − 2 × (Pressure Height / 1000)",
                f"2. ISA Temp Calc: 15 − 2 × ({ph/1000:.1f}) = {isa_temp:.1f}°C",
                f"3. ISA Deviation: OAT - ISA Temp = {oat:+d}°C - ({isa_temp:.1f})°C",
                f"4. Answer: {correct:+d}°C"
            ]
        }
        
    else:  # density_alt
        da_raw, da_rounded, isa_temp, isa_dev, temp_correction = calculate_density_altitude(ph, oat)
        correct = da_rounded
        
        text = random.choice(DENSITY_ALT_TEMPLATES).format(pressure_height=ph, oat=oat)
        display_type = random.choice(['mcq', 'typein'])
        
        if display_type == 'mcq':
            options, option_meanings = generate_density_alt_mcq(correct, ph, oat, isa_dev)
        else:
            options = []
            option_meanings = {}
        
        # Format options with ft
        if display_type == 'mcq':
            options = [f"{opt} ft" for opt in options]
        
        feedback_map = {
            "correct": "Good job!",
            "wrong_sign": "This option is incorrect, you most likely subtracted/added the temperature deviation incorrectly in relation to the PA",
            "no_isa": "This option is incorrect, you most likely did not account for ISA DEV",
            "random_wrong": "This option is incorrect."
        }
        
        solution = {
            "params": {
                "PA": f"{ph} ft",
                "OAT": f"{oat:+d}°C"
            },
            "steps": [
                f"1. ISA Temp Formula: 15 − 2 × (Pressure Height / 1000)",
                f"2. ISA Temp Calc: 15 − 2 × ({ph/1000:.1f}) = {isa_temp:.1f}°C",
                f"3. ISA Deviation: OAT - ISA Temp = {oat:+d}°C - {isa_temp:.1f}°C = {isa_dev:+.1f}°C",
                f"4. Temp Correction: ISA Dev × 120 = {isa_dev:.1f} × 120 = {temp_correction:.0f} ft",
                f"5. Density Height: Pressure Height + Correction = {ph} + ({temp_correction:.0f}) ft",
                f"6. Rounded Answer: {correct} ft"
            ]
        }
    
    return {
        'marks': 1,
        'label': '1 Mark -- Density Altitude',
        'category': 'density',
        'question': text,
        'type': display_type,
        'options': options,
        'correct': correct,
        'pressure_height': ph,
        'oat': oat,
        'isa_temp': isa_temp,
        'isa_dev': isa_dev if question_subtype == 'density_alt' else int(round(isa_dev)),
        'question_subtype': question_subtype,
        'option_meanings': option_meanings,
        'feedback_options': feedback_map,
        'solution': solution,
        'raw_answer': da_raw if question_subtype == 'density_alt' else correct
    }

# ---------------------- DENSITY ALTITUDE (2 mark) ----------------------
DENSITY_2MARK_TEMPLATE = [
    "Given OAT {oat:+d} °C and QNH {qnh} hPa at {airport_name}, determine the Density Altitude. Round your answer to the nearest 10 ft.",
    "Calculate the Density Altitude at {airport_name} with OAT {oat:+d} °C and QNH {qnh} hPa. Round to the nearest 10 ft.",
    "Compute the Density Altitude for {airport_name} given OAT of {oat:+d} °C and QNH of {qnh} hPa. Round your result to the nearest 10 ft.",
    "At {airport_name}, the outside air temperature is {oat:+d} °C and the QNH is {qnh} hPa. Calculate the Density Altitude and round it to the nearest 10 ft.",
    "Determine the Density Altitude at {airport_name} when the OAT is {oat:+d} °C and the QNH is reported as {qnh} hPa. Provide your answer rounded to the nearest 10 ft."
]

def generate_density_2mark_params():
    # Select a random airport from AIRPORT_DATA
    airport_name = random.choice(list(AIRPORT_DATA.keys()))
    elevation = AIRPORT_DATA[airport_name]  # This is just the elevation value
    
    # QNH range 980-1040
    qnh = random.choice(range(980, 1041))
    
    # OAT range -20 to +40
    oat = random.choice(range(-20, 41))
    
    return airport_name, elevation, qnh, oat

def calculate_density_2mark(elevation, qnh, oat):
    # Calculate pressure height
    ph_raw = elevation + (1013 - qnh) * 30
    ph_rounded = round10(ph_raw)
    
    # Calculate ISA temperature at pressure height
    thousands = ph_raw / 1000  # Use raw value for accuracy
    isa_temp = 15 - 2 * thousands
    
    # Calculate ISA deviation
    isa_dev = oat - isa_temp
    
    # Calculate temperature correction
    temp_correction = isa_dev * 120
    
    # Calculate density altitude
    da_raw = ph_raw + temp_correction
    da_rounded = round10(da_raw)
    
    return {
        'ph_raw': ph_raw,
        'ph_rounded': ph_rounded,
        'isa_temp': isa_temp,
        'isa_dev': isa_dev,
        'temp_correction': temp_correction,
        'da_raw': da_raw,
        'da_rounded': da_rounded
    }

def generate_density_2mark_mcq(correct_answer, calc_results, elevation, qnh, oat):
    ph_raw = calc_results['ph_raw']
    isa_dev = calc_results['isa_dev']
    
    # Option B: +/- error of ISA DEV (wrong sign on temperature correction)
    wrong_isa_correction = -isa_dev * 120
    option_b = round10(ph_raw + wrong_isa_correction)
    
    # Option C: +/- error of QNH difference (wrong sign on QNH calculation)
    wrong_ph = elevation - (1013 - qnh) * 30  # Wrong sign in pressure height calc
    correct_temp_correction = isa_dev * 120
    option_c = round10(wrong_ph + correct_temp_correction)
    
    # Option D: +/- error for both QNH AND ISA DEV
    option_d = round10(wrong_ph + wrong_isa_correction)
    
    options = [correct_answer, option_b, option_c, option_d]
    
    # Ensure all options end in 0 and are unique
    options = [round10(opt) for opt in options]
    options = list(dict.fromkeys(options))
    
    # If we don't have 4 unique options, add variations
    while len(options) < 4:
        # Try elevation only (no corrections)
        if elevation not in options:
            options.append(elevation)
        # Try pressure height only (no temp correction)
        elif calc_results['ph_rounded'] not in options:
            options.append(calc_results['ph_rounded'])
        else:
            # Add random variation
            random_option = correct_answer + random.choice([-200, -150, -100, 100, 150, 200])
            random_option = round10(random_option)
            if random_option not in options:
                options.append(random_option)
    
    # Trim to 4 options and store meanings
    options = options[:4]
    
    option_meanings = {
        correct_answer: "correct",
        option_b: "wrong_isa_sign",
        option_c: "wrong_qnh_sign",
        option_d: "both_wrong"
    }
    
    random.shuffle(options)
    return options, option_meanings

def get_density_2mark_question():
    airport_name, elevation, qnh, oat = generate_density_2mark_params()
    
    # Calculate all values
    calc_results = calculate_density_2mark(elevation, qnh, oat)
    
    # Generate question text
    text = random.choice(DENSITY_2MARK_TEMPLATE).format(
        oat=oat,
        qnh=qnh,
        airport_name=airport_name
    )
    
    # Randomly choose display type
    display_type = random.choice(['mcq', 'typein'])
    
    if display_type == 'mcq':
        options, option_meanings = generate_density_2mark_mcq(
            calc_results['da_rounded'], 
            calc_results, 
            elevation, 
            qnh, 
            oat
        )
    else:
        options = []
        option_meanings = {}
    
    # Create feedback map
    feedback_map = {
        "correct": "Good job!",
        "wrong_isa_sign": "This option is incorrect, you most likely made an error with the ISA deviation calculation",
        "wrong_qnh_sign": "This option is incorrect, you most likely made an error with the QNH/pressure height calculation",
        "both_wrong": "This option is incorrect, you most likely made errors with both QNH and ISA deviation calculations"
    } 
    
    # Create solution
    solution = {
        "params": {
            "Elevation": f"{elevation} ft",
            "QNH": f"{qnh}",
            "OAT": f"{oat:+d}°C"
        },
        "steps": [
            f"1. Pressure Height: {calc_results['ph_rounded']} ft (Calculated from elevation and QNH)",
            f"2. ISA Temp: 15 - 2 × ({calc_results['ph_raw']/1000:.3f}) = {calc_results['isa_temp']:.3f}°C",
            f"3. ISA Deviation: {oat}°C - {calc_results['isa_temp']:.3f}°C = {calc_results['isa_dev']:.3f}°C",
            f"4. Temp Correction: ISA Dev × 120 = {calc_results['isa_dev']:.3f} × 120 = {calc_results['temp_correction']:.2f} ft",
            f"5. Density Height: Pressure Height + Correction = {calc_results['ph_raw']:.2f} + ({calc_results['temp_correction']:.2f})",
            f"6. Rounded Answer: {calc_results['da_rounded']} ft"
        ]
    }
    
    return {
        'marks': 2,
        'label': '2 Marks -- Density Altitude',
        'category': 'density_2mark',
        'question': text,
        'type': display_type,
        'options': options,
        'correct': calc_results['da_rounded'],
        'airport': airport_name,  # Just the name
        'airport_name': airport_name,
        'elevation': elevation,
        'elev': elevation,  # Also include as 'elev' for consistency
        'qnh': qnh,
        'oat': oat,
        'ph_raw': calc_results['ph_raw'],
        'ph_rounded': calc_results['ph_rounded'],
        'isa_temp': calc_results['isa_temp'],
        'isa_dev': calc_results['isa_dev'],
        'temp_correction': calc_results['temp_correction'],
        'temp_effect': calc_results['temp_correction'],  # Alias for frontend compatibility
        'da_raw': calc_results['da_raw'],
        'option_meanings': option_meanings,
        'feedback_options': feedback_map,
        'solution': solution,
        'calc_results': calc_results
    }

# ---------------------- FASTAPI ROUTES ----------------------
@density_router.get("/density", response_class=HTMLResponse)
async def density_home(request: Request):
    return templates.TemplateResponse("density.html", {"request": request})

@density_router.post("/density", response_class=HTMLResponse)
async def density_post(request: Request, marks: str = Form(...), question_type: str = Form(...)):
    return templates.TemplateResponse("density_index.html", {
        "request": request,
        "marks": marks,
        "question_type": question_type
    })

@density_router.post("/density_questions")
async def api_question(data: QuestionRequest):
    data_dict = data.dict()
    marks = str(data_dict.get("marks"))
    q_type = data_dict.get("question_type")

    print(">>> /density_questions START")
    print(f"Incoming marks={marks}, q_type={q_type}")

    if q_type == "Random":
        if marks == "1":
            q_type = random.choice(["Pressure", "Density"])
        elif marks == "2":
            q_type = "Density"
        print(f"Randomized q_type={q_type}")

    # --- Generate Question
    if marks == "1" and q_type == "Pressure":
        question = get_pressure_altitude_question()
    elif marks == "1" and q_type == "Density":
        question = get_density_altitude_question()
    elif marks == "2" and q_type == "Density":
        question = get_density_2mark_question()
    else:
        raise HTTPException(status_code=400, detail="Question type not implemented")

    print(">>> Generated question")
    print("category:", question.get("category"))
    print("type:", question.get("type"))
    print("correct:", question.get("correct"))

    # --- Process MCQ Options
    if question.get("type") == "mcq":
        labels = ["A", "B", "C", "D"]
        original_options = question.get("options", [])
        option_meanings = question.get("option_meanings", {})
        feedback_map = question.get("feedback_options", {})

        print("original_options:", original_options)
        print("option_meanings:", option_meanings)
        print("feedback_map:", feedback_map)

        formatted_options = []
        for i in range(min(4, len(original_options))):
            opt_value = original_options[i]
            print(f"   raw opt[{i}]={opt_value}")

            # --- Extract raw int
            if isinstance(opt_value, str) and ("°C" in opt_value or "ft" in opt_value):
                raw_val = str(opt_value).replace("°C", "").replace("ft", "").replace("+", "").replace(" ", "").strip()
                raw_val = int(raw_val) if raw_val.lstrip('-').isdigit() else raw_val
            else:
                raw_val = int(opt_value) if str(opt_value).lstrip('-').isdigit() else opt_value
            print(f"      -> raw_val={raw_val}")

            # --- Check meaning lookup
            meaning = option_meanings.get(raw_val) or option_meanings.get(str(raw_val))
            print(f"      -> meaning={meaning}")

            label = labels[i]

            # Try meaning-based (for density), fallback to label-based (for pressure)
            meaning = option_meanings.get(raw_val) or option_meanings.get(str(raw_val))
            if meaning:
                feedback_msg = feedback_map.get(meaning, "This option is incorrect.")
            else:
                feedback_msg = feedback_map.get(label, "This option is incorrect.")

            print(f"      -> label={label}, feedback_msg={feedback_msg}")

            formatted_options.append({
                "label": label,
                "value": opt_value if ("°C" in str(opt_value) or "ft" in str(opt_value)) else f"{opt_value} ft",
                "raw_value": raw_val,
                "feedback_msg_if_selected": feedback_msg
            })

        print(">>> formatted_options:", formatted_options)
        question["options"] = formatted_options

    # --- Build params object
    params_obj = {}
    if question.get("elev") is not None:
        params_obj["Elevation"] = question.get("elev")
    elif question.get("elevation") is not None:
        params_obj["Elevation"] = question.get("elevation")
    if question.get("qnh") is not None:
        params_obj["QNH"] = question.get("qnh")
    if question.get("oat") is not None:
        params_obj["OAT"] = question.get("oat")
    if question.get("airport_name") is not None:
        airport_elevation = AIRPORT_DATA.get(question.get("airport_name"))
        params_obj["Airport"] = question.get("airport_name")
        if airport_elevation is not None:
            params_obj["Airport Elevation"] = airport_elevation
    if question.get("pressure_height") is not None:
        params_obj["Pressure Height"] = question.get("pressure_height")

    # --- Answer tolerance
    if question.get("type") == "typein":
        correct_exact = question.get("correct")
        correct_answers = [correct_exact, correct_exact - 10, correct_exact + 10]
    else:
        correct_answers = [question.get("correct")]

    response = {
        "question_type": question.get("category"),
        "marks": question.get("marks"),
        "type": question.get("type"),
        "correct_answers": correct_answers,
        "parameters": params_obj,
        "question_text": question.get("question") or question.get("text"),
        "solution": question.get("solution") or {},
        "options": question.get("options") or [],
        "raw_answer": question.get("raw_answer"),
        "rounding_tolerance": "±10 ft"
    }
    
    print("===== [/density_questions] outgoing =====")
    print(f"category: {response.get('question_type')}, marks: {response.get('marks')}, type: {response.get('type')}")
    print(f"correct_answers: {response.get('correct_answers')}")
    print(f"parameters: {response.get('parameters')}")
    print("options:", response.get("options"))
    print("====================================")
    
    # --- Add missing fields for density questions to response
    if question.get("category") == "density":
        response["question_subtype"] = question.get("question_subtype")
        response["pressure_height"] = question.get("pressure_height")
        response["oat"] = question.get("oat")
        response["isa_temp"] = question.get("isa_temp")
        response["isa_dev"] = question.get("isa_dev")
        response["option_meanings"] = question.get("option_meanings")
        response["feedback_options"] = question.get("feedback_options")

    elif question.get("category") == "density_2mark":
        response["question_subtype"] = "density_alt"  # Set for 2-mark questions
        response["elevation"] = question.get("elevation") or question.get("elev")
        response["qnh"] = question.get("qnh")
        response["oat"] = question.get("oat")
        response["isa_temp"] = question.get("isa_temp")
        response["isa_dev"] = question.get("isa_dev")
        response["calc_results"] = question.get("calc_results")
        response["da_raw"] = question.get("da_raw")
        response["option_meanings"] = question.get("option_meanings")
        response["feedback_options"] = question.get("feedback_options")

    # Ensure elev and qnh are present at top level for all questions
    response['elev'] = question.get('elev') or question.get('elevation')
    response['qnh'] = question.get('qnh')

    return JSONResponse(content=response)

@density_router.post("/api/density_check_answer")
async def api_check_answer(data: AnswerCheckRequest):
    data_dict = data.dict()
    
    q_type = (data_dict.get("type") or "").strip().lower()
    category = (data_dict.get("category") or "").strip().lower()

    user_answer_raw = data_dict.get("user_answer", "")
    try:
        user_val = int(str(user_answer_raw).strip())
    except Exception:
        print("[CHECK] Invalid user_answer:", user_answer_raw)
        return JSONResponse(content={"is_correct": False, "feedback": "Please select a valid option."})

    correct_answer_raw = data_dict.get("correct_answer")

    # fallback if frontend didn't send correct_answer
    if correct_answer_raw is None:
        correct_answers_list = data_dict.get("correct_answers")
        if isinstance(correct_answers_list, list) and correct_answers_list:
            correct_answer_raw = correct_answers_list[0]

    try:
        correct_answer_payload = int(correct_answer_raw)
    except Exception:
        return JSONResponse(content={"is_correct": False, "feedback": "Invalid question data (correct answer)."})

    elev_raw = data_dict.get("elev")
    qnh_raw = data_dict.get("qnh")
    try:
        elev = int(elev_raw) if elev_raw is not None else None
        qnh = int(qnh_raw) if qnh_raw is not None else None
    except Exception:
        print("[CHECK] Invalid elev/qnh:", {"elev": elev_raw, "qnh": qnh_raw})
        return JSONResponse(content={"is_correct": False, "feedback": "Invalid question parameters."})

    print("========== /api/density_check_answer ==========")
    print(f"category={category}  type={q_type}")
    print(f"user_val={user_val}  correct_answer_payload={correct_answer_payload}")
    print(f"params: elev={elev}, qnh={qnh}")

    is_correct = False
    feedback = "This option is incorrect."

    try:
        # Handle density questions
        if category == "density":
            params = data_dict.get("params") or {}
            
            # Extract parameters with proper fallbacks
            question_subtype = params.get("question_subtype") or data_dict.get("question_subtype")
            pressure_height = params.get("pressure_height") or data_dict.get("pressure_height")
            oat = params.get("oat") or data_dict.get("oat")
            isa_temp = params.get("isa_temp") or data_dict.get("isa_temp")
            isa_dev = params.get("isa_dev") or data_dict.get("isa_dev")
            
            # Also update elev and qnh from params if not available at root level
            if elev is None:
                elev = params.get("elevation") or data_dict.get("elevation")
            if qnh is None:
                qnh = params.get("qnh") or data_dict.get("qnh")
            
            feedback_map = params.get("feedback_options") or data_dict.get("feedback_options") or {}
            option_meanings = params.get("option_meanings") or data_dict.get("option_meanings") or {}

            print(f"Density params: ph={pressure_height}, oat={oat}, subtype={question_subtype}")
            
            if q_type == "mcq":
                # For MCQ, find which option was selected
                selected_option = data_dict.get("selected_label")  # We'll need to pass this from frontend
                
                # Match user value to determine feedback
                if user_val == correct_answer_payload:
                    is_correct = True
                    feedback = "Good job!"
                else:
                    # Determine which wrong answer type was selected
                    if question_subtype == "isa_dev":
                        if user_val == int(round(isa_temp)):
                            feedback = "This option is incorrect, you most likely calculated what ISA should be, rather than the ISA DEV"
                        elif user_val == oat:
                            feedback = "This option is incorrect. You most likely did not account for the difference in temperature from ISA."
                        else:
                            feedback = "This option is incorrect, you most likely did not look at the difference between the two temperatures (ISA and ISA DEV)"
                    else:  # density_alt
                        # Check for specific error types
                        wrong_sign_val = round10(pressure_height - isa_dev * 120)
                        no_isa_val = round10(pressure_height + oat * 120)
                        
                        if abs(user_val - wrong_sign_val) <= 10:
                            feedback = "This option is incorrect, you most likely subtracted/added the temperature deviation incorrectly in relation to the PA"
                        elif abs(user_val - no_isa_val) <= 10:
                            feedback = "This option is incorrect, you most likely did not account for ISA DEV"
                        else:
                            feedback = "This option is incorrect."
            else:  # typein
                if question_subtype == "isa_dev":
                    if abs(user_val - correct_answer_payload) == 0:
                        is_correct = True
                        feedback = "Good job!"
                    elif user_val == int(round(isa_temp)):
                        feedback = "This option is incorrect, you most likely calculated what ISA should be, rather than the ISA DEV"
                    elif user_val == oat:
                        feedback = "This option is incorrect. You most likely did not account for the difference in temperature from ISA."
                    else:
                        feedback = "This option is incorrect, you most likely did not look at the difference between the two temperatures (ISA and ISA DEV)"
                else:  # density_alt
                    # Accept within ±10 ft for density altitude
                    if abs(user_val - correct_answer_payload) <= 10:
                        is_correct = True
                        feedback = "Good job!"
                    else:
                        wrong_sign_val = round10(pressure_height - isa_dev * 120)
                        no_isa_val = round10(pressure_height + oat * 120)
                        
                        if abs(user_val - wrong_sign_val) <= 10:
                            feedback = "This option is incorrect, you most likely subtracted/added the temperature deviation incorrectly in relation to the PA"
                        elif abs(user_val - no_isa_val) <= 10:
                            feedback = "This option is incorrect, you most likely did not account for ISA DEV"
                        else:
                            feedback = "This option is incorrect."
        
        elif category == "density_2mark":
            params = data_dict.get("params") or {}
            calc_results = params.get("calc_results") or {}
            elevation = params.get("elevation")
            qnh = params.get("qnh")
            oat = params.get("oat")
            da_raw = calc_results.get("da_raw") or params.get("da_raw")
            
            print(f"Density 2mark params: elev={elevation}, qnh={qnh}, oat={oat}")
            
            if q_type == "typein":
                # Accept within ±10 ft
                if da_raw and abs(user_val - da_raw) <= 10:
                    is_correct = True
                    feedback = "Good job!"
                else:
                    # Check for common errors
                    if calc_results:
                        wrong_isa = round10(calc_results['ph_raw'] - calc_results['isa_dev'] * 120)
                        wrong_qnh = round10(elevation - (1013 - qnh) * 30 + calc_results['temp_correction'])
                        
                        if abs(user_val - wrong_isa) <= 10:
                            feedback = "This option is incorrect, you most likely made an error with the ISA deviation calculation"
                        elif abs(user_val - wrong_qnh) <= 10:
                            feedback = "This option is incorrect, you most likely made an error with the QNH/pressure height calculation"
                        else:
                            feedback = "This option is incorrect."
            else:  # mcq
                if user_val == correct_answer_payload:
                    is_correct = True
                    feedback = "Good job!"
                else:
                    # Determine error type based on selected value
                    if calc_results:
                        wrong_isa = round10(calc_results['ph_raw'] - calc_results['isa_dev'] * 120)
                        wrong_qnh = round10(elevation - (1013 - qnh) * 30 + calc_results['temp_correction'])
                        both_wrong = round10(elevation - (1013 - qnh) * 30 - calc_results['isa_dev'] * 120)
                        
                        if user_val == wrong_isa:
                            feedback = "This option is incorrect, you most likely made an error with the ISA deviation calculation"
                        elif user_val == wrong_qnh:
                            feedback = "This option is incorrect, you most likely made an error with the QNH/pressure height calculation"
                        elif user_val == both_wrong:
                            feedback = "This option is incorrect, you most likely made errors with both QNH and ISA deviation calculations"
                        else:
                            feedback = "This option is incorrect."
                       
        elif category in ("pressure") and elev is not None and qnh is not None:
            pa_raw = elev + (1013 - qnh) * 30
            pa_correct = round10(pa_raw)
            wrong_sign = round10(elev - (1013 - qnh) * 30)
            elevation_only = round10(elev)

            print(f"calc: pa_raw={pa_raw}  pa_correct(round10)={pa_correct}")
            print(f"calc: wrong_sign(round10)={wrong_sign}  elevation_only(round10)={elevation_only}")

            if q_type == "typein":
                typein_correct = abs(user_val - pa_raw) <= 10
                typein_wrong_sign = (user_val == wrong_sign)
                typein_elev_only = (user_val == elevation_only)
                print(f"compare(typein): correct±10={typein_correct}, wrong_sign={typein_wrong_sign}, elev_only={typein_elev_only}")

                if typein_correct:
                    is_correct = True
                    feedback = "Good job!"
                elif typein_wrong_sign:
                    feedback = "This option is incorrect, you most likely subtracted/added incorrectly from QNE"
                elif typein_elev_only:
                    feedback = "This option is incorrect, you most likely did not account for change in QNH"
                else:
                    feedback = "This option is incorrect."
            else:
                mcq_correct = (user_val == pa_correct == correct_answer_payload)
                mcq_wrong_sign = (user_val == wrong_sign)
                mcq_elev_only = (user_val == elevation_only)
                print(f"compare(mcq): correct={mcq_correct}, wrong_sign={mcq_wrong_sign}, elev_only={mcq_elev_only}")

                if mcq_correct:
                    is_correct = True
                    feedback = "Good job!"
                elif mcq_wrong_sign:
                    feedback = "This option is incorrect, you most likely subtracted/added incorrectly from QNE"
                elif mcq_elev_only:
                    feedback = "This option is incorrect, you most likely did not account for change in QNH"
                else:
                    feedback = "This option is incorrect."
        else:
            print("[CHECK] Fallback path, category/params missing or unsupported category")
            if user_val == correct_answer_payload:
                is_correct = True
                feedback = "Good job!"
            else:
                feedback = "This option is incorrect."

        print(f"RESULT: is_correct={is_correct}, feedback='{feedback}'")
        print("========================================\n")

        return JSONResponse(content={
            "is_correct": is_correct,
            "feedback": feedback,
            "debug": {
                "category": category,
                "type": q_type,
                "user_val": user_val,
                "correct_answer_payload": correct_answer_payload,
                "elev": elev, "qnh": qnh,
                "pa_raw": pa_raw if 'pa_raw' in locals() else None,
                "pa_correct_round10": pa_correct if 'pa_correct' in locals() else None,
                "wrong_sign_round10": wrong_sign if 'wrong_sign' in locals() else None,
                "elevation_only_round10": elevation_only if 'elevation_only' in locals() else None
            }
        })

    except Exception as e:
        print("[CHECK] Exception:", e)
        return JSONResponse(content={"is_correct": False, "feedback": "Unknown error occurred."})

