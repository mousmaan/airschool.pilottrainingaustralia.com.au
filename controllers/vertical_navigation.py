import random
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

# Create a router for this part of the application
router = APIRouter()
templates = Jinja2Templates(directory="templates")

# --- Question Generation Logic ---

def generate_climb_distance_question():
    """
    Generates a 2-mark question about calculating the distance a climb would take.
    """
    while True:
        initial_alt = random.choice(range(570, 1151, 50))  # 570 to 1150 ft
        target_alt = random.choice(range(500, 11001, 500))  # 500 to 11000 ft
        if target_alt > initial_alt:  # avoid negative altitude_to_gain
            break

    roc = random.randint(25, 60) * 10  # 250 to 600 fpm
    gs = random.choice(range(85, 111, 5))  # 85 to 110 kts

    altitude_to_gain = target_alt - initial_alt
    time_to_climb_min = altitude_to_gain / roc
    climb_distance = round((time_to_climb_min / 60) * gs)

    question = (
        f"An aircraft has departed a runway with elevation {initial_alt}ft AMSL and is climbing to {target_alt}ft "
        f"at {roc} feet per minute. Determine the distance the climb would take if it is maintaining a groundspeed of {gs}kts during the climb (nearest 100 fpm)."
    )

    solution = [
        f"Step 1: Determine altitude to gain.\n{target_alt}ft - {initial_alt}ft = {altitude_to_gain}ft",
        f"Step 2: Determine the time to climb.\n{altitude_to_gain}ft ÷ {roc}ft/min = {time_to_climb_min:.2f} mins",
        f"Step 3: Determine the climb distance using the time (in hours) and the groundspeed.\n({time_to_climb_min:.2f} mins ÷ 60) × {gs}kts = {climb_distance:.2f}nm"
    ]
    return {"question": question, "solution": solution, "type": "2_mark"}


def generate_required_roc_question():
    """
    Generates a 2-mark question about calculating the required rate of climb to clear an obstacle.
    """
    while True:
        distance = random.choice(range(15, 41, 5))  # 15 to 40 nm
        current_alt = random.choice(range(2000, 4001, 100))
        mountain_alt = random.choice(range(4500, 6001, 100))
        clearance = random.choice(range(500, 1501, 100))
        required_alt = mountain_alt + clearance
        if required_alt > current_alt:  # avoid negative altitude_to_climb
            break

    gs = random.choice(range(85, 111, 5))

    time_to_climb_hr = distance / gs
    time_to_climb_min = time_to_climb_hr * 60
    altitude_to_climb = required_alt - current_alt
    required_roc = round(altitude_to_climb / time_to_climb_min)

    question = (
        f"The aircraft is currently {distance}nm from a mountain with elevation {mountain_alt}ft. "
        f"Calculate the required rate of climb from the current position at {current_alt}ft to clear the mountain by {clearance}ft, "
        f"if the groundspeed is {gs}kts.  (nearest 100 fpm)"
    )

    solution = [
        f"Step 1: Calculate the time available to climb in minutes.\n{distance}nm ÷ {gs}kts = {time_to_climb_hr:.3f}hrs × 60 = {time_to_climb_min:.2f}mins.",
        f"Step 2: Determine the required final altitude.\nMountain elevation {mountain_alt}ft + {clearance}ft clearance = {required_alt}ft.",
        f"Step 3: Determine the total altitude to climb.\n{required_alt}ft – {current_alt}ft = {altitude_to_climb}ft to climb.",
        f"Step 4: Determine the rate of climb required.\n{altitude_to_climb}ft ÷ {time_to_climb_min:.2f}mins = {required_roc:.0f}ft/min"
    ]
    return {"question": question, "solution": solution, "type": "2_mark"}


def generate_descent_distance_question():
    """
    Generates a 2-mark question about calculating how far out to start a descent.
    """
    while True:
        airport_elev = random.randint(20, 50) * 10  # 200 to 500 ft
        circuit_alt = random.choice(range(800, 1501, 50))  # 800 to 1500 ft
        initial_alt = random.choice(range((airport_elev + circuit_alt + 3000),
                                          (airport_elev + circuit_alt + 8000), 500))
        if initial_alt > airport_elev + circuit_alt:  # ensure positive
            break

    gs = random.choice(range(85, 111, 5))
    rod = random.randint(40, 70) * 10  # 400 to 700 fpm

    altitude_to_descend = initial_alt - (circuit_alt + airport_elev)
    time_to_descend_min = altitude_to_descend / rod
    descent_distance = round((time_to_descend_min / 60) * gs)

    question = (
        f"An aircraft is flying at A{initial_alt//100:03d} and wishes to descend to a circuit altitude of {circuit_alt}ft above "
        f"an airport with elevation {airport_elev}ft. The groundspeed during the descent will be {gs}kts and the rate of descent "
        f"{rod} feet per minute. Calculate how far from the airport the aircraft must start the descent. (nearest 100 fpm)"
    )

    solution = [
        f"Step 1: Determine the total altitude to descend.\n{initial_alt}ft – {circuit_alt}ft – {airport_elev}ft = {altitude_to_descend}ft.",
        f"Step 2: Determine the time to descend.\n{altitude_to_descend}ft ÷ {rod}ft/min = {time_to_descend_min:.2f}mins.",
        f"Step 3: Determine the descent distance.\n({time_to_descend_min:.2f}mins ÷ 60) × {gs}kts = {descent_distance:.2f}nm."
    ]
    return {"question": question, "solution": solution, "type": "2_mark"}


def generate_required_rod_question():
    """
    Generates a 2-mark question about calculating the required rate of descent.
    """
    while True:
        airport_elev = random.randint(500, 1500)
        circuit_alt = random.randint(10, 15) * 100  # 1000 to 1500 ft
        initial_alt = random.choice(range((airport_elev + circuit_alt + 2000),
                                          (airport_elev + circuit_alt + 7000), 500))
        final_alt = airport_elev + circuit_alt
        if initial_alt > final_alt:  # avoid negative altitude_to_lose
            break

    gs = random.choice(range(85, 111, 5))
    distance = random.randint(20, 35)  # 20 to 35 nm

    time_to_descend_hr = distance / gs
    time_to_descend_min = time_to_descend_hr * 60
    altitude_to_lose = initial_alt - final_alt
    required_rod = round(altitude_to_lose / time_to_descend_min / 100) * 100
    required_rod = max(100, required_rod)  # never below 100 fpm

    altitude_code = f"A{initial_alt // 100:03d}"

    question = (
        f"An aircraft cruising at {altitude_code} is required to descend to a circuit height of "
        f"{circuit_alt}ft over an airport with elevation {airport_elev}ft. "
        f"The GS will be {gs}kts during the descent. "
        f"If the descent must be started {distance}nm from the airport, "
        f"what rate of descent is required? (nearest 100 fpm)"
    )

    solution = [
        f"Step 1: Calculate the time available to descend in minutes.\n"
        f"{distance}nm ÷ {gs}kts = {time_to_descend_hr:.3f}hrs × 60 = {time_to_descend_min:.2f}mins.",
        f"Step 2: Determine the altitude at which the descent will end.\n"
        f"Elevation {airport_elev}ft + {circuit_alt}ft = {final_alt}ft.",
        f"Step 3: Determine the altitude to lose during the descent.\n"
        f"{initial_alt}ft – {final_alt}ft = {altitude_to_lose}ft to lose.",
        f"Step 4: Determine the rate of descent required.\n"
        f"{altitude_to_lose}ft ÷ {time_to_descend_min:.2f}mins = {required_rod:.0f}ft/min."
    ]
    return {"question": question, "solution": solution, "type": "2_mark"}

# --- 3 Mark Questions (With Dynamic Diagram Data) ---

def generate_octa_climb_question():
    """
    Generates a 3-mark question about commencing a climb while remaining OCTA.
    """
    initial_alt = 2500
    target_alt = random.choice([6500, 7500, 8500])
    roc = random.randint(40, 60) * 10 # 400 to 600 fpm
    gs = random.choice(range(85, 111, 5))
    initial_dist = 40 
    critical_alt = 6000
    critical_dist = 50

    alt_to_climb_to_critical = critical_alt - initial_alt
    time_to_reach_critical_alt_min = alt_to_climb_to_critical / roc
    dist_covered_to_critical_alt = (time_to_reach_critical_alt_min / 60) * gs
    start_climb_dist = critical_dist - dist_covered_to_critical_alt
    start_climb_dist = round(start_climb_dist)

    start_climb_dist = max(10, start_climb_dist)  # Ensure positive distance
    question = f"Refer to the figure below. An aircraft is cruising at {initial_alt}ft at position 'A' ({initial_dist}nm from the aerodrome). The pilot wishes to commence a continuous climb OCTA to {target_alt}ft. If the rate of climb is {roc}ft/min, and the groundspeed during climb is {gs}kts, what is the earliest distance from the aerodrome at which the climb may be commenced?"

    solution = [
        f"To remain OCTA (Outside Controlled Airspace), the aircraft must NOT reach {critical_alt}ft before {critical_dist}nm from the aerodrome.",
        f"Step 1: Calculate the altitude to gain to reach the critical level.\n{critical_alt}ft - {initial_alt}ft = {alt_to_climb_to_critical}ft.",
        f"Step 2: Calculate the time it will take.\n{alt_to_climb_to_critical}ft / {roc}fpm = {time_to_reach_critical_alt_min:.2f} mins.",
        f"Step 3: Calculate the distance covered during this part of the climb.\n({time_to_reach_critical_alt_min:.2f} mins / 60) * {gs}kts = {dist_covered_to_critical_alt:.1f}nm.",
        f"Step 4: To ensure the aircraft is at or below {critical_alt}ft at the {critical_dist}nm boundary, the climb must be started {dist_covered_to_critical_alt:.1f}nm before the boundary.",
        f"Therefore, the earliest the climb can be commenced is at ({critical_dist}nm - {dist_covered_to_critical_alt:.1f}nm) = {start_climb_dist:.1f}nm from the aerodrome."
    ]
    return {
        "question": question,
        "solution": solution,
        "type": "3_mark",
        "diagram_data": {
            "initialAlt": initial_alt,
            "targetAlt": target_alt,
            "initialDist": initial_dist,
            "criticalAlt": critical_alt,
            "criticalDist": critical_dist,
            "cta_steps": [
                {"dist": 50, "ll": 6000},
                {"dist": 30, "ll": 4000},
            ]
        }
    }


def generate_multi_step_roc_question():
    """
    Generates a 3-mark question on minimum ROC over multiple CTA steps.
    """
    # Define possible distance and altitude ranges
    distance_options = [
        [20, 30, 50],      # Short range
        [15, 25, 40, 60],  # Medium range
        [20, 35, 50, 75]  # Long range with more steps
    ]
    
    altitude_options = [
        [2000, 3000, 4000],      # Low altitude
        [2500, 4500, 6500],      # Medium altitude
        [4000, 6000, 8000]  # High altitude
    ]
    
    # Randomly select distance and altitude profiles
    distances = random.choice(distance_options)
    altitudes = random.choice(altitude_options)
    
    # Ensure we have enough steps for the selected distances
    num_steps = min(len(distances) - 1, len(altitudes) - 1)
    
    # Set initial parameters - ensure initial altitude is below first step
    initial_dist = distances[0]
    initial_alt = random.randrange(
        altitudes[0] - 1000, 
        altitudes[0], 
        100
    )

    gs = random.choice(range(85, 111, 5))
    protection = random.choice([500, 1000])
    
    # Calculate ROC requirements for each segment
    roc_requirements = []
    current_alt = initial_alt
    
    for i in range(num_steps):
        segment_dist = distances[i+1] - distances[i]
        segment_end_ll = altitudes[i+1]
        segment_target_alt = segment_end_ll + protection
        
        # Calculate altitude gain for this segment
        alt_gain = segment_target_alt - current_alt
        
        # Calculate time available
        time_min = (segment_dist / gs) * 60
        
        # Calculate required ROC
        required_roc = alt_gain / time_min
        roc_requirements.append(required_roc)
        
        # Update current altitude for next segment
        current_alt = segment_target_alt
    
    # Find the limiting ROC (highest required)
    limiting_roc = max(roc_requirements)
    limiting_roc_rounded = round(limiting_roc / 100) * 100  # Round to nearest 100
    
    # Generate question text
    distance_str = ", ".join([f"{d}nm" for d in distances[1:]])
    altitude_str = ", ".join([f"{a}ft" for a in altitudes[1:]])
    
    question = f"Refer to the figure below. An aircraft is at X ({initial_dist}nm out) at {initial_alt}ft. The climbing GS is {gs}kts. If controlled airspace protection of {protection}ft above the lower limit is desired, what is the minimum constant rate of climb (to the nearest 100fpm) to clear all CTA steps? The CTA has steps at {distance_str} with lower limits of {altitude_str} respectively."

    # Generate solution steps
    solution = ["The most limiting (highest) rate of climb required for any segment must be determined."]
    
    current_alt = initial_alt
    for i in range(num_steps):
        segment_dist = distances[i+1] - distances[i]
        segment_end_ll = altitudes[i+1]
        segment_target_alt = segment_end_ll + protection
        alt_gain = segment_target_alt - current_alt
        time_min = (segment_dist / gs) * 60
        required_roc = alt_gain / time_min
        
        solution.append(f"Segment {i+1}: From {distances[i]}nm to {distances[i+1]}nm")
        solution.append(f"At {distances[i+1]}nm, the CTA LL is {segment_end_ll}ft. Required altitude = {segment_end_ll}ft + {protection}ft = {segment_target_alt}ft.")
        solution.append(f"Altitude to gain = {segment_target_alt}ft - {current_alt}ft = {alt_gain}ft.")
        solution.append(f"Time available = ({segment_dist}nm / {gs}kts) * 60 = {time_min:.1f} mins.")
        solution.append(f"Required ROC = {alt_gain}ft / {time_min:.1f} mins = {required_roc:.0f}fpm.")
        
        current_alt = segment_target_alt
    
    solution.append("Conclusion")
    solution.append(f"The required rates are {', '.join([f'{roc:.0f}fpm' for roc in roc_requirements])}.")
    solution.append(f"The higher rate must be maintained.")
    solution.append(f"Therefore, the minimum constant rate of climb is {limiting_roc_rounded:.0f}fpm.")
    
    # Prepare diagram data
    cta_steps = [{"dist": distances[i+1], "ll": altitudes[i+1]} for i in range(num_steps)]
    
    return {
        "question": question,
        "solution": solution,
        "type": "3_mark",
       "diagram_data": {
        "initialAlt": initial_alt,
        "targetAlt": altitudes[-1] + protection,
        "initialDist": initial_dist,
        "criticalAlt": altitudes[1],  # First step altitude
        "criticalDist": distances[1],  # First step distance
        "cta_steps": cta_steps
    }
    }

# --- FastAPI Routes ---

@router.get("/Vertical_Navigation", response_class=HTMLResponse)
async def index(request: Request):
    """Renders the main page (Vertical_Navigation.html)."""
    return templates.TemplateResponse("Vertical_Navigation.html", {"request": request})

@router.get("/api/Vertical_Navigation")
async def get_question():
    """API endpoint to get a randomly generated question."""
    # List of all available question generator functions
    question_generators = [
        # 2 Mark Questions
        generate_climb_distance_question,
        generate_required_roc_question,
        generate_descent_distance_question,
        generate_required_rod_question,
        # 3 Mark Questions
        generate_octa_climb_question,
        generate_multi_step_roc_question
    ]
    # Select a random function from the list and call it to get question data
    random_question_func = random.choice(question_generators)
    question_data = random_question_func()
    
    # Return the data as a JSON response
    return JSONResponse(content=question_data)