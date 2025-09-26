import random
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
import math

cross_wind_router = APIRouter()
templates = Jinja2Templates(directory="templates")

def calculate_wind(hdg, crs, gs, tas):
    """
    Calculate wind direction and strength from given parameters
    """
    # Convert headings to radians
    hdg_rad = math.radians(hdg)
    
    # Calculate aircraft vector components
    acft_x = tas * math.sin(hdg_rad)
    acft_y = tas * math.cos(hdg_rad)
    
    # Calculate ground vector components
    gs_rad = math.radians(crs)
    gs_x = gs * math.sin(gs_rad)
    gs_y = gs * math.cos(gs_rad)
    
    # Calculate wind vector components
    wind_x = gs_x - acft_x
    wind_y = gs_y - acft_y
    
    # Calculate wind speed
    wind_speed = math.sqrt(wind_x**2 + wind_y**2)
    
    # Calculate wind direction (where wind is blowing TO)
    if wind_x == 0 and wind_y == 0:
        wind_dir_to = 0
    else:
        wind_dir_to = math.degrees(math.atan2(wind_x, wind_y))
        if wind_dir_to < 0:
            wind_dir_to += 360
    
    # Convert to direction wind is blowing FROM
    wind_dir_from = (wind_dir_to + 180) % 360
    
    return wind_dir_from, wind_speed

def generate_wind_question():
    """
    Generate a valid wind calculation question that meets all constraints
    """
    while True:
        # Apply all constraints to inputs
        hdg = random.choice([x for x in range(1, 360, 5)])  
        # Pick CRS as a multiple of 5 between 0-360
        crs = random.choice([x for x in range(0, 361, 5)])   # CRS: divisible by 5
        tas = random.choice([110, 115, 120, 125, 130])  # TAS: 110-130, divisible by 5
        gs = random.randint(90, 150)  # GS: 90-150, whole number
        hdg_str = f"{hdg:03d}"
        crs_str = f"{crs:03d}"
        # Calculate wind
        wind_dir, wind_speed = calculate_wind(hdg, crs, gs, tas)
        
        # Apply constraints to wind results
        wind_dir = round(wind_dir / 10) * 10  # Make divisible by 10
        wind_speed = round(wind_speed / 5) * 5  # Make divisible by 5
        
        # Ensure wind speed is within 10-40 range
        if 10 <= wind_speed <= 40:
            break
    
    question = (
        f"Calculate the wind strength and direction provided HDG is {hdg_str}°, "
        f"CRS of {crs_str}°, Groundspeed of {gs} kts and TAS of {tas} kts."
    )

    solution = {
        "formula": "Wind = Ground Vector - Aircraft Vector",
        "step1": f"Aircraft vector (HDG {hdg_str}°, TAS {tas} kts):",
        "step2": f"Ground vector (CRS {crs_str}°, GS {gs} kts):",
        "step3": f"Wind: {wind_dir}°M at {wind_speed} kts",
        "calculation": f"Wind: {wind_dir}°M at {wind_speed} kts"
    }

    return {
        "question_type": "Wind Calculation",
        "question": question,
        "parameters": {
            "hdg": hdg,
            "crs": crs,
            "gs": gs,
            "tas": tas
        },
        "solution": solution,
        "answer": {
            "wind_direction": wind_dir,
            "wind_speed": wind_speed,
            "units": "kts"
        }
    }

def generate_crosswind_question():
    """
    Generate crosswind calculation question (1 mark)
    """
    runway_number = random.choice(range(1, 36))

    # Map runway number ranges to course
    if 1 <= runway_number <= 9:
        runway_crs = runway_number * 10
    elif 15 <= runway_number <= 19:
        runway_crs = 200
    elif 20 <= runway_number <= 24:
        runway_crs = 250
    elif 25 <= runway_number <= 30:
        runway_crs = 300
    elif 31 <= runway_number <= 36:
        runway_crs = 360
    else:
        runway_crs = runway_number * 10
    
    diff = random.choice(range(10, 91, 10))
    if random.choice([True, False]):
        wind_dir = (runway_crs + diff) % 360
    else:
        wind_dir = (runway_crs - diff) % 360

    wind_speed = random.choice(range(5, 80, 5))
    crosswind = round(wind_speed * math.sin(math.radians(diff)))

    question = (
        f"An aircraft is cleared to land runway {str(runway_number).zfill(2)} "
        f"({runway_crs:03d}°M). The surface wind is reported as "
        f"{wind_dir:03d}°M at {wind_speed} kts. Determine the crosswind component."
    )

    solution = {
        "formula": "Crosswind = Wind Speed × sin(Angle Difference)",
        "step1": f"Runway course: {runway_crs:03d}°",
        "step2": f"Wind direction: {wind_dir:03d}°",
        "step3": f"Wind speed: {wind_speed} kts",
        "step4": f"Angle difference: {diff}°",
        "calculation": f"Crosswind = {wind_speed} × sin({diff}°) = {crosswind} kts"
    }

    return {
        "question_type": "1 Mark Question - Crosswind",
        "question": question,
        "solution": solution,
        "parameters": {
            "runway_crs": runway_crs,
            "wind_dir": wind_dir,
            "wind_speed": wind_speed,
            "diff": diff
        },
        "answer": {"crosswind": crosswind, "units": "kts",
                   "wind_speed": wind_speed,
                    "wind_direction": wind_dir,
                    "runway_crs": runway_crs,
                    "diff": diff,
                   }
    }

def calculate_wind_correction(wind_dir, wind_speed, course, tas):
    """
    Calculate wind correction angle, heading, groundspeed,
    headwind/tailwind, and crosswind components.
    """
    # Wind direction blowing from
    wind_dir_blowing = (wind_dir + 180) % 360  

    # Convert to radians
    course_rad = math.radians(course)
    wind_dir_rad = math.radians(wind_dir_blowing)

    # Wind components (X = East-West, Y = North-South)
    wind_x = wind_speed * math.sin(wind_dir_rad)
    wind_y = wind_speed * math.cos(wind_dir_rad)

    # Wind correction angle
    sin_wca = (wind_speed / tas) * math.sin(wind_dir_rad - course_rad)
    wca = math.asin(sin_wca)
    wca_deg = math.degrees(wca)

    # Corrected heading
    heading = (course - wca_deg) % 360

    # Groundspeed calculation
    heading_rad = math.radians(heading)
    tas_x = tas * math.sin(heading_rad)
    tas_y = tas * math.cos(heading_rad)

    gs_x = tas_x + wind_x
    gs_y = tas_y + wind_y
    groundspeed = math.sqrt(gs_x**2 + gs_y**2)

    # --- Headwind/Tailwind and Crosswind ---
    angle_diff = math.radians(wind_dir - course)  # Wind vs course
    headwind = wind_speed * math.cos(angle_diff)  # + = headwind, - = tailwind
    crosswind = wind_speed * math.sin(angle_diff) # + = from right, - = from left

    return {
        "heading": round(heading),
        "groundspeed": round(groundspeed),
        "tailwind": round(-headwind if headwind < 0 else 0),  # convert negative headwind into tailwind
    }

def generate_heading_groundspeed_question():
    """
    Generate heading and groundspeed question (2 marks)
    """
    wind_dir = random.randint(0, 359)
    wind_speed = random.randint(10, 30)
    course = random.choice([x for x in range(0, 361) if x % 5 == 0])  # Divisible by 5
    tas = random.choice([x for x in range(80, 201) if x % 5 == 0])  # Divisible by 5

    result = calculate_wind_correction(wind_dir, wind_speed, course, tas)
    heading = result["heading"]
    groundspeed = result["groundspeed"]
    tailwind = result["tailwind"]
    gs_with_tailwind = groundspeed + tailwind
    
    question = (
        f"Given wind is {wind_dir}°/{wind_speed} kts and CRS {course}° with a TAS of {tas} kts. "
        f"determine, to the closest number, the Groundspeed and Heading"
    )
    
    options = {
        'option1': f"Heading: {heading}°, Groundspeed: {groundspeed} kts",
        'option2': f"Heading: {heading}°, Groundspeed: {gs_with_tailwind} kts",
        'option3': f"Heading: {(360 - heading) % 360}°, Groundspeed: {groundspeed} kts",
        'option4': f"Heading: {heading}°, Groundspeed: {groundspeed + 10} kts",
    }

    solution = {
        "formula": [
            "Wind correction angle = arcsin(wind_speed/tas * sin(wind_dir - course))",
            "Heading = Course - Wind correction angle",
            "Groundspeed = sqrt((tas*sin(heading) + wind_x)^2 + (tas*cos(heading) + wind_y)^2)"
        ],
        "calculation": f"Heading = {heading}°, Groundspeed = {groundspeed} kts"
    }

    return {
        "question_type": "2 Marks Question - Heading & Groundspeed",
        "question": question,
        "parameters": {
            "wind_dir": wind_dir,
            "wind_speed": wind_speed,
            "course": course,
            "tas": tas
        },
        'options': options,
        "solution": solution,
        "answer": {"heading": heading, "groundspeed": groundspeed, "units": "kts"}
    }

# -------------------- ROUTES --------------------
@cross_wind_router.get("/wind")
async def wind_api():
    """API endpoint for wind calculation question"""
    return JSONResponse(content=generate_wind_question())

@cross_wind_router.get("/crosswind")
async def crosswind_api():
    """API endpoint for crosswind question"""
    return JSONResponse(content=generate_crosswind_question())

@cross_wind_router.get("/heading_groundspeed")
async def heading_groundspeed_api():
    """API endpoint for heading and groundspeed question"""
    return JSONResponse(content=generate_heading_groundspeed_question())

@cross_wind_router.get('/cross_wind', response_class=HTMLResponse)
async def display_question(request: Request):
    """Render the HTML template"""
    return templates.TemplateResponse('crosswind.html', {"request": request})

@cross_wind_router.post('/calculate_wind')
async def calculate_wind_endpoint(request: Request):
    """Calculate wind from user input with constraint validation"""
    try:
        data = await request.json()
        hdg = int(data.get('hdg'))
        crs = int(data.get('crs'))
        gs = int(data.get('gs'))
        tas = int(data.get('tas'))
        
        # Validate constraints
        errors = []
        
        # HDG: must be a whole number (0-359)
        if not (0 <= hdg <= 359):
            errors.append("HDG must be between 0 and 359 degrees")
        
        # CRS: must be divisible by 5
        if crs % 5 != 0:
            errors.append("CRS must be divisible by 5")
        
        # Groundspeed: between 90-150kts (whole number)
        if not (90 <= gs <= 150):
            errors.append("Groundspeed must be between 90 and 150 kts")
        
        # TAS: 110-130kts, divisible by 5
        if not (110 <= tas <= 130):
            errors.append("TAS must be between 110 and 130 kts")
        if tas % 5 != 0:
            errors.append("TAS must be divisible by 5")
        
        if errors:
            return JSONResponse(content={
                'success': False,
                'error': '; '.join(errors)
            })
        
        wind_dir, wind_speed = calculate_wind(hdg, crs, gs, tas)
        
        # Apply constraints to output
        wind_dir = round(wind_dir / 10) * 10  # Make divisible by 10
        wind_speed = round(wind_speed / 5) * 5  # Make divisible by 5
        
        # Ensure wind speed is within 10-40 range
        if wind_speed < 10:
            wind_speed = 10
        elif wind_speed > 40:
            wind_speed = 40
        
        return JSONResponse(content={
            'success': True,
            'wind_direction': wind_dir,
            'wind_speed': wind_speed,
            'result': f"{wind_dir}°M and {wind_speed}kts"
        })
        
    except Exception as e:
        return JSONResponse(content={
            'success': False,
            'error': str(e)
        })