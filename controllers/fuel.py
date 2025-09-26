import random
import math
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="templates")

def calculate_gs_tas_wind(tas, fpt, wind_direction, wind_speed):
    """
    Calculate ground speed and heading based on TAS, course, and wind
    """
    # Convert to radians
    fpt_rad = math.radians(fpt)
    wind_dir_rad = math.radians(wind_direction)
    
    # Calculate wind components
    headwind = wind_speed * math.cos(wind_dir_rad - fpt_rad)
    crosswind = wind_speed * math.sin(wind_dir_rad - fpt_rad)
    
    # Calculate ground speed (approximation)
    gs = math.sqrt(tas**2 - crosswind**2) + headwind
    
    # Calculate wind correction angle
    wca = math.degrees(math.asin(crosswind / tas))
    
    # Calculate heading
    heading = (fpt - wca) % 360
    
    return round(gs, 1), round(heading, 1)

def generate_question():
    # Generate parameters according to rules
    tas = random.choice(range(90, 151, 5))
    cruise_rate = random.randint(9, 15)
    fixed_reserve_mins = random.choice([30, 45])
    variable_reserve = random.choice([0, 10, 15])
    startup_taxi = random.randint(2, 6)
    fuel_on_board = random.choice(range(25, 61, 5))
    distance = random.choice(range(80, 151, 5))
    
    # Generate FPT and ensure wind is within +/- 30 degrees
    fpt = random.randint(0, 359)
    wind_direction = (fpt + random.randint(-30, 30)) % 360
    wind_speed = random.choice(range(10, 41, 5))
    
    # Calculate fixed reserve fuel
    fixed_reserve_fuel = (fixed_reserve_mins / 60) * cruise_rate
    
    # Calculate GS and heading
    gs, heading = calculate_gs_tas_wind(tas, fpt, wind_direction, wind_speed)
    
    # Calculate ETI and flight fuel
    eti = (distance / gs) * 60
    flight_fuel = (eti / 60) * cruise_rate
    
    # Calculate variable reserve
    if variable_reserve > 0:
        variable_reserve_fuel = flight_fuel * (variable_reserve / 100)
    else:
        variable_reserve_fuel = 0
    
    # Calculate total fuel required without margin
    total_fuel_required = flight_fuel + fixed_reserve_fuel + variable_reserve_fuel + startup_taxi
    
    # Calculate margin fuel
    margin_fuel = fuel_on_board - total_fuel_required
    
    # Calculate answers
    # Total endurance
    total_endurance = ((fuel_on_board - startup_taxi) / cruise_rate) * 60
    
    # Safe endurance
    safe_endurance = ((flight_fuel + margin_fuel) / cruise_rate) * 60
    
    # Generate wrong answers for total endurance
    wrong_b = ((fuel_on_board - startup_taxi - fixed_reserve_fuel) / cruise_rate) * 60
    wrong_c = ((fuel_on_board - startup_taxi - fixed_reserve_fuel - variable_reserve_fuel) / cruise_rate) * 60
    
    # Generate wrong answers for safe endurance
    # Option B: Variable reserve calculated incorrectly
    wrong_var_reserve = (flight_fuel + fixed_reserve_fuel) * (variable_reserve / 100) if variable_reserve > 0 else 0
    total_fuel_wrong = flight_fuel + fixed_reserve_fuel + wrong_var_reserve + startup_taxi
    margin_fuel_wrong = fuel_on_board - total_fuel_wrong
    wrong_safe_b = ((flight_fuel + margin_fuel_wrong) / cruise_rate) * 60
    
    # Option C: Forgetting start/taxi fuel
    total_fuel_wrong_c = flight_fuel + fixed_reserve_fuel + variable_reserve_fuel
    margin_fuel_wrong_c = fuel_on_board - total_fuel_wrong_c
    wrong_safe_c = ((flight_fuel + margin_fuel_wrong_c) / cruise_rate) * 60
    
    # Round all answers to nearest whole number
    total_endurance = round(total_endurance)
    safe_endurance = round(safe_endurance)
    wrong_b = round(wrong_b)
    wrong_c = round(wrong_c)
    wrong_safe_b = round(wrong_safe_b)
    wrong_safe_c = round(wrong_safe_c)
    
    # Create question data
    question_data = {
        "parameters": {
            "TAS": f"{tas} kts",
            "Cruise fuel flow rate": f"{cruise_rate}USG/hr", 
            "Fixed reserve": f"{fixed_reserve_mins} mins",
            "Variable reserve": f"{variable_reserve}%",
            "Start up and Taxi": f"{startup_taxi} USG",
            "Fuel on Board at Start-up": f"{fuel_on_board} USG",
            "Wind forecast": f"{wind_direction} M at {wind_speed}kts",
            "FPT (CRS)": f"{fpt} M",
            "Distance": f"{distance} nm",
            "Calculated GS": round(gs, 1),
            "Calculated Heading": round(heading, 1),
            "Calculated ETI": round(eti, 1),
            "Calculated Flight Fuel": round(flight_fuel, 1)
        },
        "questions": {
            "2mark": {
                "question": "What is the total endurance?",
                "correct_answer": total_endurance,
                "options": {
                    "A": total_endurance,
                    "B": wrong_b,
                    "C": wrong_c,
                    "D": safe_endurance
                },
                "feedback": {
                    "A": "Good job!",
                    "B": "This option is incorrect, you most likely accounted for Fixed Reserve",
                    "C": "This option is incorrect, you most likely used variable and fixed reserve",
                    "D": "This option is incorrect, you most likely calculated Safe endurance"
                },
                "solution": f"Total endurance (mins)= Total fuel - Startup/Taxi / Cruise fuel flow × 60\nSubstitution: ({fuel_on_board}-{startup_taxi})/{cruise_rate} × 60\n= {total_endurance} mins"
            },
            "3mark": {
                "question": "What is the Safe endurance?",
                "correct_answer": safe_endurance,
                "options": {
                    "A": safe_endurance,
                    "B": wrong_safe_b,
                    "C": wrong_safe_c,
                    "D": total_endurance
                },
                "feedback": {
                    "A": "Good job!",
                    "B": "This option is incorrect, you most likely calculated Variable Reserve incorrectly",
                    "C": "This option is incorrect, you most likely did not account for start/taxi fuel",
                    "D": "This option is incorrect, you most likely calculated Total endurance"
                },
                "solution": f"Safe endurance (mins) = (Flight Fuel + Margin Fuel) / Cruise fuel flow × 60\nFlight fuel = {round(flight_fuel, 1)} USG\nVariable reserve: {variable_reserve}% of {round(flight_fuel, 1)} = {round(variable_reserve_fuel, 1)} USG\nFixed reserve: {round(fixed_reserve_fuel, 1)} USG\nStart up/Taxi: {startup_taxi} USG\nAll reserves and allowances: {round(variable_reserve_fuel, 1)}+{round(fixed_reserve_fuel, 1)}+{startup_taxi} = {round(variable_reserve_fuel + fixed_reserve_fuel + startup_taxi, 1)} USG\nMargin: {fuel_on_board}-{round(flight_fuel + variable_reserve_fuel + fixed_reserve_fuel + startup_taxi, 1)} = {round(margin_fuel, 1)} USG\nSubstitution in formula: ({round(flight_fuel, 1)} + {round(margin_fuel, 1)}) / {cruise_rate} × 60\n= {safe_endurance} mins"
            }
        }
    }
    
    return question_data

@router.get('/api/generate_question', response_class=JSONResponse)
async def get_question():
    question = generate_question()
    return question

@router.get('/fuel', response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("fuel.html", {"request": request})