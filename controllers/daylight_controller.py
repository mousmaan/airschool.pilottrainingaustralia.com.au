from fastapi import FastAPI, Request, Form, APIRouter
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import json
import random
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional


daylight_router = APIRouter()
templates = Jinja2Templates(directory="./templates")

# Arc to Time conversion table
ARC_TO_TIME = {
    110: {"hours": 7, "mins": 20}, 111: {"hours": 7, "mins": 24}, 112: {"hours": 7, "mins": 28},
    113: {"hours": 7, "mins": 32}, 114: {"hours": 7, "mins": 36}, 115: {"hours": 7, "mins": 40},
    116: {"hours": 7, "mins": 44}, 117: {"hours": 7, "mins": 48}, 118: {"hours": 7, "mins": 52},
    119: {"hours": 7, "mins": 56}, 120: {"hours": 8, "mins": 0}, 121: {"hours": 8, "mins": 4},
    122: {"hours": 8, "mins": 8}, 123: {"hours": 8, "mins": 12}, 124: {"hours": 8, "mins": 16},
    125: {"hours": 8, "mins": 20}, 126: {"hours": 8, "mins": 24}, 127: {"hours": 8, "mins": 28},
    128: {"hours": 8, "mins": 32}, 129: {"hours": 8, "mins": 36}, 130: {"hours": 8, "mins": 40},
    131: {"hours": 8, "mins": 44}, 132: {"hours": 8, "mins": 48}, 133: {"hours": 8, "mins": 52},
    134: {"hours": 8, "mins": 56}, 135: {"hours": 9, "mins": 0}, 136: {"hours": 9, "mins": 4},
    137: {"hours": 9, "mins": 8}, 138: {"hours": 9, "mins": 12}, 139: {"hours": 9, "mins": 16},
    140: {"hours": 9, "mins": 20}, 141: {"hours": 9, "mins": 24}, 142: {"hours": 9, "mins": 28},
    143: {"hours": 9, "mins": 32}, 144: {"hours": 9, "mins": 36}, 145: {"hours": 9, "mins": 40},
    146: {"hours": 9, "mins": 44}, 147: {"hours": 9, "mins": 48}, 148: {"hours": 9, "mins": 52},
    149: {"hours": 9, "mins": 56}, 150: {"hours": 10, "mins": 0}, 151: {"hours": 10, "mins": 4},
    152: {"hours": 10, "mins": 8}, 153: {"hours": 10, "mins": 12}, 154: {"hours": 10, "mins": 16},
    155: {"hours": 10, "mins": 20}, 156: {"hours": 10, "mins": 24}, 157: {"hours": 10, "mins": 28},
    158: {"hours": 10, "mins": 32}, 159: {"hours": 10, "mins": 36}
}

import os
import json

def daylight_load_questions():
    """Load questions from daylight_data.txt file"""
    try:
        # Get the directory where this controller file is located
        current_dir = os.path.dirname(__file__)
        # Go up one level to project root, then into data folder
        file_path = os.path.join(current_dir, "..", "data", "daylight_data.txt")
        
        with open(file_path, "r", encoding='utf-8') as file:
            data = json.load(file)
        return data
    except FileNotFoundError:
        return {"2_marks": [], "3_marks": []}


def daylight_parse_longitude(longitude_str: str) -> float:
    """Parse longitude string and return total degrees as decimal"""
    clean_str = longitude_str.replace('Â', '').replace('°', "'").replace('"', '').replace("'", "'")
    parts = clean_str.split("'")
    
    if len(parts) >= 2:
        degrees = int(''.join(filter(str.isdigit, parts[0])))
        minutes = int(''.join(filter(str.isdigit, parts[1])))
        return degrees + (minutes / 60)
    match = re.search(r'(\d+)', longitude_str)
    if match:
        return float(match.group(1))
    return 150.0

def daylight_calculate_arc_conversion(longitude_degrees: float) -> Dict[str, int]:
    """Get arc to time conversion from the table"""
    rounded_degrees = round(longitude_degrees)
    if rounded_degrees in ARC_TO_TIME:
        return ARC_TO_TIME[rounded_degrees]
    closest_degree = min(ARC_TO_TIME.keys(), key=lambda x: abs(x - rounded_degrees))
    return ARC_TO_TIME[closest_degree]

def daylight_generate_2mark_options(question_data: Dict, is_mcq: Optional[bool] = None) -> Dict:
    """Generate options for 2-mark BOD/EOD questions"""
    question_text = question_data["question"]
    minutes_offset = 0
    if "after" in question_text or "before" in question_text:
        match = re.search(r'(\d+)\s+minutes?\s+(after|before)', question_text)
        if match:
            minutes_offset = int(match.group(1))
    
    if is_mcq is None:
        is_mcq = random.choice([True, False])
    
    if question_data["type"] == "BOD":
        return daylight_generate_bod_options(question_data, minutes_offset, is_mcq)
    else:
        return daylight_generate_eod_options(question_data, minutes_offset, is_mcq)

def daylight_generate_bod_options(question_data: Dict, minutes_offset: int, is_mcq: bool) -> Dict:
    """Generate options for BOD (Beginning of Daylight) questions"""
    bod_time = datetime.strptime(question_data["BOD_time"], "%H:%M")
    target_time = bod_time + timedelta(minutes=minutes_offset)
    
    # Parse longitude components
    def parse_longitude_components(long_str):
        clean_str = long_str.replace('°', "'").replace('"', '').replace("'", "'")
        parts = clean_str.split("'")
        if len(parts) >= 2:
            degrees = int(''.join(filter(str.isdigit, parts[0])))
            minutes = int(''.join(filter(str.isdigit, parts[1])))
            return degrees, minutes
        return 150, 0
    
    # Calculate arc to time
    def calculate_arc_to_time(degrees, minutes):
        total_minutes = degrees * 4
        total_seconds = minutes * 4
        total_minutes += total_seconds / 60
        hours = int(total_minutes // 60)
        mins = int(total_minutes % 60)
        return hours, mins
    
    # Parse BOD longitude
    long_degrees, long_minutes = parse_longitude_components(question_data["BOD_long"])
    arc_hours, arc_mins = calculate_arc_to_time(long_degrees, long_minutes)
    
    # Calculate UTC
    utc_time = target_time - timedelta(hours=arc_hours, minutes=arc_mins)
    
    # Original day number
    day_num = int(question_data['date'].split()[0])
    
    # UTC day number for day rollover
    utc_day_num = day_num
    if utc_time.hour > target_time.hour:  # Went to previous day
        utc_day_num = day_num - 1
    
    # Calculate EST/AEST (UTC + 10)
    est_time = utc_time + timedelta(hours=10)
    
    # AEST day number (only increment if crossing midnight)
    aest_day_num = day_num
    if (utc_time + timedelta(hours=10)).day > utc_time.day:  # AEST crosses to next day
        aest_day_num += 1
    
    # Correct answer is the EST time
    correct_answer = f"{aest_day_num:02d}{est_time.strftime('%H%M')} EST"
    
    if is_mcq:
        print("=== DEBUG BOD Options ===")
        print(f"Target time: {target_time.strftime('%H:%M')}")
        print(f"UTC time: {utc_time.strftime('%H:%M')} on day {utc_day_num}")
        print(f"EST time: {est_time.strftime('%H:%M')} on day {aest_day_num}")
        print(f"Correct answer: {correct_answer}")
        
        # Generate the 4 specific options for 2-mark BOD
        optA = correct_answer
        optB = f"{utc_day_num:02d}{utc_time.strftime('%H%M')} UTC"
        
        random_day = day_num + random.choice([-1, 1])
        random_hour_offset = random.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])
        random_time = est_time + timedelta(hours=random_hour_offset)
        optC = f"{random_day:02d}{random_time.strftime('%H%M')} EST"
        
        no_mins_utc = bod_time - timedelta(hours=arc_hours, minutes=arc_mins)
        no_mins_est = no_mins_utc + timedelta(hours=10)
        no_mins_day = day_num
        if (no_mins_utc + timedelta(hours=10)).day > no_mins_utc.day:
            no_mins_day += 1
        optD = f"{no_mins_day:02d}{no_mins_est.strftime('%H%M')} EST"
        
        # Create option-feedback pairs with explicit mapping
        options_with_feedback = [
            {
                "text": optA,
                "feedback": "Good job!",
                "is_correct": True,
                "type": "correct"
            },
            {
                "text": optB,
                "feedback": "This option is incorrect, you most likely did not change UTC into LST",
                "is_correct": False,
                "type": "utc_error"
            },
            {
                "text": optC,
                "feedback": "This option is incorrect",
                "is_correct": False,
                "type": "random_error"
            },
            {
                "text": optD,
                "feedback": f"This option is incorrect, you most likely did not account for {minutes_offset} mins as per the question",
                "is_correct": False,
                "type": "no_minutes"
            }
        ]
        
        print(f"Option A (correct): {optA}")
        print(f"Option B (UTC): {optB}")
        print(f"Option C (random): {optC}")
        print(f"Option D (no mins): {optD}")
        print("=== END DEBUG BOD ===")
        
        # Shuffle the options
        random.shuffle(options_with_feedback)
        
        # Create final options dict with explicit feedback mapping
        options = {}
        feedback = {}
        correct_letter = ""
        
        for i, option_data in enumerate(options_with_feedback):
            letter = chr(65 + i)  # A, B, C, D
            options[letter] = option_data["text"]
            feedback[letter] = option_data["feedback"]
            
            if option_data["is_correct"]:
                correct_letter = letter
        
        return {
            "options": options,
            "correct": correct_letter,
            "correct_answer": correct_answer,
            "is_mcq": True,
            "feedback": feedback
        }
    else:
        return {
            "correct_answer": correct_answer,
            "is_mcq": False,
            "feedback": {
                "correct": "Good job!",
                "incorrect": f"Incorrect. The correct answer is {correct_answer}"
            }
        }

def daylight_generate_eod_options(question_data: Dict, minutes_offset: int, is_mcq: bool) -> Dict:
    """Generate options for EOD (End of Daylight) questions"""
    eod_time = datetime.strptime(question_data["EOD_time"], "%H:%M")
    target_time = eod_time - timedelta(minutes=minutes_offset)
    
    def parse_longitude_components(long_str):
        clean_str = long_str.replace('°', "'").replace('"', '').replace("'", "'")
        parts = clean_str.split("'")
        if len(parts) >= 2:
            degrees = int(''.join(filter(str.isdigit, parts[0])))
            minutes = int(''.join(filter(str.isdigit, parts[1])))
            return degrees, minutes
        return 150, 0
    
    def calculate_arc_to_time(degrees, minutes):
        total_minutes = degrees * 4
        total_seconds = minutes * 4
        total_minutes += total_seconds / 60
        hours = int(total_minutes // 60)
        mins = int(total_minutes % 60)
        return hours, mins
    
    eod_long_degrees, eod_long_minutes = parse_longitude_components(question_data["EOD_long"])
    eod_arc_hours, eod_arc_mins = calculate_arc_to_time(eod_long_degrees, eod_long_minutes)
    utc_time = target_time - timedelta(hours=eod_arc_hours, minutes=eod_arc_mins)
    
    dep_long_degrees, dep_long_minutes = parse_longitude_components(
        question_data.get("departure_long", question_data.get("BOD_long", ""))
    )
    dep_arc_hours, dep_arc_mins = calculate_arc_to_time(dep_long_degrees, dep_long_minutes)
    departure_lmt = utc_time + timedelta(hours=dep_arc_hours, minutes=dep_arc_mins)
    
    day_num = int(question_data['date'].split()[0])
    correct_answer = f"{day_num:02d}{departure_lmt.strftime('%H%M')} LMT"
    
    if is_mcq:
        print("=== DEBUG EOD Options ===")
        print(f"Target time: {target_time.strftime('%H:%M')}")
        print(f"UTC time: {utc_time.strftime('%H:%M')}")
        print(f"Departure LMT: {departure_lmt.strftime('%H:%M')}")
        print(f"Correct answer: {correct_answer}")
        
        # Generate the 4 specific options for 2-mark EOD
        optA = correct_answer
        optB = f"{day_num:02d}{utc_time.strftime('%H%M')} UTC"
        
        random_day = day_num + random.choice([-1, 1])
        random_hour_offset = random.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])
        random_time = departure_lmt + timedelta(hours=random_hour_offset)
        optC = f"{random_day:02d}{random_time.strftime('%H%M')} LMT"
        
        no_mins_utc = eod_time - timedelta(hours=eod_arc_hours, minutes=eod_arc_mins)
        no_mins_lmt = no_mins_utc + timedelta(hours=dep_arc_hours, minutes=dep_arc_mins)
        optD = f"{day_num:02d}{no_mins_lmt.strftime('%H%M')} LMT"
        
        # Create option-feedback pairs with explicit mapping
        options_with_feedback = [
            {
                "text": optA,
                "feedback": "Good job!",
                "is_correct": True,
                "type": "correct"
            },
            {
                "text": optB,
                "feedback": "This option is incorrect, you most likely did not change UTC",
                "is_correct": False,
                "type": "utc_error"
            },
            {
                "text": optC,
                "feedback": "This option is incorrect",
                "is_correct": False,
                "type": "random_error"
            },
            {
                "text": optD,
                "feedback": f"This option is incorrect, you most likely did not account for {minutes_offset} mins as per the question",
                "is_correct": False,
                "type": "no_minutes"
            }
        ]
        
        print(f"Option A (correct): {optA}")
        print(f"Option B (UTC): {optB}")
        print(f"Option C (random): {optC}")
        print(f"Option D (no mins): {optD}")
        print("=== END DEBUG EOD ===")
        
        # Shuffle the options
        random.shuffle(options_with_feedback)
        
        # Create final options dict with explicit feedback mapping
        options = {}
        feedback = {}
        correct_letter = ""
        
        for i, option_data in enumerate(options_with_feedback):
            letter = chr(65 + i)  # A, B, C, D
            options[letter] = option_data["text"]
            feedback[letter] = option_data["feedback"]
            
            if option_data["is_correct"]:
                correct_letter = letter
        
        return {
            "options": options,
            "correct": correct_letter,
            "correct_answer": correct_answer,
            "is_mcq": True,
            "feedback": feedback
        }
    else:
        return {
            "correct_answer": correct_answer,
            "is_mcq": False,
            "feedback": {
                "correct": "Good job!",
                "incorrect": f"Incorrect. The correct answer is {correct_answer}"
            }
        }


def daylight_generate_3mark_options(question_data: Dict) -> Dict:
    """Generate options for 3-mark daylight duration questions"""
    def parse_longitude_components(long_str):
        clean_str = long_str.replace('°', "'").replace('"', '').replace("'", "'")
        parts = clean_str.split("'")
        if len(parts) >= 2:
            degrees = int(''.join(filter(str.isdigit, parts[0])))
            minutes = float(''.join(filter(lambda x: x.isdigit() or x == '.', parts[1])))
            return degrees, minutes
        return 150, 0
    
    def calculate_arc_to_time(degrees, minutes):
        total_minutes = degrees * 4 + (minutes * 4 / 60)
        hours = int(total_minutes // 60)
        mins = int(total_minutes % 60)
        return hours, mins
    
    # Parse longitudes
    dep_long_degrees, dep_long_minutes = parse_longitude_components(question_data["departure_long"])
    arr_long_degrees, arr_long_minutes = parse_longitude_components(question_data["arrival_long"])
    
    # Calculate UTC times
    bod_time = datetime.strptime(question_data["BOD_time"], "%H:%M")
    eod_time = datetime.strptime(question_data["EOD_time"], "%H:%M")
    
    dep_arc_hours, dep_arc_mins = calculate_arc_to_time(dep_long_degrees, dep_long_minutes)
    arr_arc_hours, arr_arc_mins = calculate_arc_to_time(arr_long_degrees, arr_long_minutes)
    
    bod_utc = bod_time - timedelta(hours=dep_arc_hours, minutes=dep_arc_mins)
    eod_utc = eod_time - timedelta(hours=arr_arc_hours, minutes=arr_arc_mins)
    
    # Handle day rollover
    day_num = int(question_data['date'].split()[0])
    bod_utc_day = day_num
    eod_utc_day = day_num
    if bod_utc.hour > bod_time.hour:
        bod_utc_day -= 1
    if eod_utc.hour > eod_time.hour:
        eod_utc_day -= 1
    
    # Calculate correct duration
    if bod_utc_day == eod_utc_day:
        duration = eod_utc - bod_utc
    else:
        midnight = bod_utc.replace(hour=0, minute=0) + timedelta(days=1)
        part1 = midnight - bod_utc
        part2 = eod_utc - midnight.replace(hour=0, minute=0)
        duration = part1 + part2
    
    hours = duration.seconds // 3600
    minutes = (duration.seconds % 3600) // 60
    correct_answer = f"{hours}hrs {minutes}mins"
    
    print("=== DEBUG 3-mark Options ===")
    print(f"Correct duration: {correct_answer}")
    
    # Calculate LMT difference (used LMT time difference instead of UTC difference)
    lmt_duration = eod_time - bod_time
    if lmt_duration.total_seconds() < 0:
        lmt_duration = timedelta(days=1) + lmt_duration
    lmt_hours = int(lmt_duration.total_seconds() // 3600)
    lmt_minutes = int((lmt_duration.total_seconds() % 3600) // 60)
    lmt_answer = f"{lmt_hours}hrs {lmt_minutes}mins"
    
    # Calculate swapped airports (BOD for arrival airport, EOD for departure airport)
    swapped_bod_utc = bod_time - timedelta(hours=arr_arc_hours, minutes=arr_arc_mins)
    swapped_eod_utc = eod_time - timedelta(hours=dep_arc_hours, minutes=dep_arc_mins)
    
    swapped_bod_day = day_num
    swapped_eod_day = day_num
    if swapped_bod_utc.hour > bod_time.hour:
        swapped_bod_day -= 1
    if swapped_eod_utc.hour > eod_time.hour:
        swapped_eod_day -= 1
    
    if swapped_bod_day == swapped_eod_day:
        swapped_duration = swapped_eod_utc - swapped_bod_utc
    else:
        midnight = swapped_bod_utc.replace(hour=0, minute=0) + timedelta(days=1)
        part1 = midnight - swapped_bod_utc
        part2 = swapped_eod_utc - midnight.replace(hour=0, minute=0)
        swapped_duration = part1 + part2
    
    if swapped_duration.total_seconds() < 0:
        swapped_duration = timedelta(days=1) + swapped_duration
    
    swapped_hours = int(swapped_duration.total_seconds() // 3600)
    swapped_minutes = int((swapped_duration.total_seconds() % 3600) // 60)
    swapped_answer = f"{swapped_hours}hrs {swapped_minutes}mins"
    
    # Random option (±2hr, ±30min from correct answer)
    random_hours = hours + random.choice([-2, -1, 1, 2])
    random_minutes = minutes + random.choice([-30, -15, 15, 30])
    if random_minutes >= 60:
        random_hours += 1
        random_minutes -= 60
    elif random_minutes < 0:
        random_hours -= 1
        random_minutes += 60
    random_hours = max(0, random_hours)
    random_minutes = max(0, random_minutes)
    random_answer = f"{random_hours}hrs {random_minutes}mins"
    
    # Ensure unique options
    options_set = {correct_answer, lmt_answer, swapped_answer}
    while random_answer in options_set:
        random_hours = hours + random.choice([-2, -1, 1, 2])
        random_minutes = minutes + random.choice([-30, -15, 15, 30])
        if random_minutes >= 60:
            random_hours += 1
            random_minutes -= 60
        elif random_minutes < 0:
            random_hours -= 1
            random_minutes += 60
        random_hours = max(0, random_hours)
        random_minutes = max(0, random_minutes)
        random_answer = f"{random_hours}hrs {random_minutes}mins"
    
    # Generate the 4 specific options for 3-mark
    # a) Correct answer
    optA = correct_answer
    
    # b) Used LMT time difference instead of UTC difference
    optB = lmt_answer
    
    # c) Swapped BOD and EOD for airports
    optC = swapped_answer
    
    # d) Random number ±2hrs and ±30mins from correct
    optD = random_answer
    
    print(f"Option A (correct): {optA}")
    print(f"Option B (LMT error): {optB}")
    print(f"Option C (swapped): {optC}")
    print(f"Option D (random): {optD}")
    print("=== END DEBUG 3-mark ===")
    
    # Create options list and shuffle
    options_list = [
        ("A", optA),
        ("B", optB),
        ("C", optC),
        ("D", optD)
    ]
    
    random.shuffle(options_list)
    
    # Create final options dict
    options = {}
    correct_letter = ""
    
    for letter, option_text in options_list:
        # Find new position after shuffle
        new_letter = chr(65 + len(options))  # A, B, C, D based on current length
        options[new_letter] = option_text
        
        # Track which letter has the correct answer
        if option_text == optA:  # optA is always the correct answer
            correct_letter = new_letter
    
    return {
        "options": options,
        "correct": correct_letter,
        "correct_answer": correct_answer,
        "is_mcq": True,
        "feedback": {}  # We'll use the separate feedback function
    }

def daylight_generate_solution(question_data: Dict, mark_type: str) -> str:
    """Generate detailed solution steps with graph images"""
    if mark_type == "2":
        return daylight_generate_2mark_solution(question_data)
    else:
        return daylight_generate_3mark_solution(question_data)

def daylight_generate_2mark_solution(question_data: Dict) -> str:
    """Generate solution for 2-mark questions matching the exact format"""
    question_text = question_data["question"]
    match = re.search(r'(\d+)\s+minutes?\s+(after|before)', question_text)
    minutes_offset = int(match.group(1)) if match else 0
    direction = match.group(2) if match else "after"
    
    def format_coordinate(coord_str):
        if not coord_str or coord_str == "":
            return "N/A"
        coord_str = coord_str.replace('°', "'").replace('"', '').replace("'", "'")
        parts = coord_str.split("'")
        if len(parts) >= 2:
            degrees = parts[0].strip()
            minutes_part = parts[1].strip()
            direction_letter = ""
            for char in minutes_part[::-1]:
                if char.isalpha():
                    direction_letter = char
                    break
            minutes_clean = ''.join(filter(str.isdigit, minutes_part))
            return f"{degrees}°{minutes_clean}'{direction_letter}"
        return coord_str
    
    def parse_longitude_components(long_str):
        clean_str = long_str.replace('°', "'").replace('"', '').replace("'", "'")
        parts = clean_str.split("'")
        if len(parts) >= 2:
            degrees = int(''.join(filter(str.isdigit, parts[0])))
            minutes = int(''.join(filter(str.isdigit, parts[1])))
            return degrees, minutes
        return 150, 0
    
    def calculate_arc_to_time(degrees, minutes):
        total_minutes = degrees * 4
        total_seconds = minutes * 4
        total_minutes += total_seconds / 60
        hours = int(total_minutes // 60)
        mins = int(total_minutes % 60)
        return hours, mins
    
    if question_data["type"] == "BOD":
        primary_airport = question_data.get("BOD_airport", "")
        primary_lat = format_coordinate(question_data.get("BOD_lat", ""))
        primary_long_str = question_data.get("BOD_long", "")
        primary_long = format_coordinate(primary_long_str)
        primary_time = question_data.get("BOD_time", "")
        time_type = "BOD (Beginning of Daylight)"
        secondary_airport = question_data.get("arrival_airport", "N/A")
        secondary_lat = format_coordinate(question_data.get("arrival_lat", ""))
        secondary_long = format_coordinate(question_data.get("arrival_long", ""))
        long_degrees, long_minutes = parse_longitude_components(primary_long_str)
    else:
        primary_airport = question_data.get("EOD_airport", "")
        primary_lat = format_coordinate(question_data.get("EOD_lat", ""))
        primary_long_str = question_data.get("EOD_long", "")
        primary_long = format_coordinate(primary_long_str)
        primary_time = question_data.get("EOD_time", "")
        time_type = "EOD (End of Daylight)"
        secondary_airport = question_data.get("departure_airport", "N/A")
        secondary_lat = format_coordinate(question_data.get("departure_lat", ""))
        secondary_long_str = question_data.get("departure_long", "")
        secondary_long = format_coordinate(secondary_long_str)
        long_degrees, long_minutes = parse_longitude_components(primary_long_str)
    
    arc_hours, arc_mins = calculate_arc_to_time(long_degrees, long_minutes)
    base_time = datetime.strptime(primary_time, "%H:%M")
    
    if question_data["type"] == "BOD" and direction == "after":
        target_time = base_time + timedelta(minutes=minutes_offset)
        operation = f"+{minutes_offset} mins"
    elif question_data["type"] == "BOD" and direction == "before":
        target_time = base_time - timedelta(minutes=minutes_offset)
        operation = f"-{minutes_offset} mins"
    elif question_data["type"] == "EOD" and direction == "before":
        target_time = base_time - timedelta(minutes=minutes_offset)
        operation = f"{minutes_offset} mins prior"
    else:
        target_time = base_time + timedelta(minutes=minutes_offset)
        operation = f"+{minutes_offset} mins"
    
    utc_time = target_time - timedelta(hours=arc_hours, minutes=arc_mins)
    day_num = int(question_data['date'].split()[0])
    if utc_time.hour > target_time.hour:
        utc_day_str = " (previous day)"
        utc_day_num = day_num - 1
    else:
        utc_day_str = ""
        utc_day_num = day_num
    
    date_str = question_data['date']
    if date_str:
        parts = date_str.split()
        if len(parts) >= 2:
            day = parts[0]
            month = parts[1]
            if day.endswith('1') and not day.endswith('11'):
                day_formatted = f"{day}st"
            elif day.endswith('2') and not day.endswith('12'):
                day_formatted = f"{day}nd"
            elif day.endswith('3') and not day.endswith('13'):
                day_formatted = f"{day}rd"
            else:
                day_formatted = f"{day}th"
            date_formatted = f"{day_formatted} {month}"
        else:
            date_formatted = date_str
    else:
        date_formatted = "N/A"
    
    graph_html = ""
    if "graph_img" in question_data and question_data["graph_img"]:
        graph_html = f'<img src="/static/{question_data["graph_img"].replace("./", "")}" alt="Graph" style="max-width: 300px; height: auto; margin: 10px 0;">\n'
    
    if question_data["type"] == "BOD":
        minute_seconds = long_minutes * 4
        solution = f"""Parameters: 
{primary_airport} ({primary_airport.replace('Y', '')}) {primary_lat} {primary_long}, {secondary_airport} ({secondary_airport.replace('Y', '')}) {secondary_lat} {secondary_long}, Date:{date_formatted}
{graph_html}BOD (Beginning of Daylight) {primary_airport}: {base_time.strftime('%H%M')} LMT
{operation} = {target_time.strftime('%H%M')} LMT

Arc to Time:
{long_degrees}° = {long_degrees * 4} mins = {long_degrees * 4 // 60}hr {long_degrees * 4 % 60}mins
{long_minutes}' = {minute_seconds} seconds
{target_time.strftime('%H:%M')} - {arc_hours}hr {arc_mins} mins
={utc_time.strftime('%H:%M')} UTC{utc_day_str}

UTC to AEST:
AEST = UTC + 10
{utc_time.strftime('%H:%M')} + 10hrs
={(utc_time + timedelta(hours=10)).strftime('%H:%M')} AEST (EST also means the same as AEST)

Therefore, answer = {day_num:02d}{(utc_time + timedelta(hours=10)).strftime('%H%M')} (can also be written as {(utc_time + timedelta(hours=10)).strftime('%H:%M')} on the {day_formatted} in the options)"""
    else:
        dep_degrees, dep_minutes = parse_longitude_components(secondary_long_str)
        dep_arc_hours, dep_arc_mins = calculate_arc_to_time(dep_degrees, dep_minutes)
        solution = f"""Parameters:
{secondary_airport} ({secondary_airport.replace('Y', '')}) {secondary_lat} {secondary_long}, {primary_airport} ({primary_airport.replace('Y', '')}) {primary_lat} {primary_long}, Date:{date_formatted}
{graph_html}Step 1: Calculate EOD = {base_time.strftime('%H%M')} LMT
{operation} = {target_time.strftime('%H%M')} LMT

Step 2. Convert LMT to UTC
{primary_long} = {long_degrees * 4 + long_minutes * 4 // 60} mins = {arc_hours}hrs {arc_mins} mins
{target_time.strftime('%H:%M')} - {arc_hours}hrs {arc_mins} mins
={utc_time.strftime('%H:%M')} UTC

Step 3. Convert UTC to {secondary_airport} LMT
{secondary_long} = {dep_degrees}° × 4 = {dep_arc_hours}hr {dep_arc_mins}m
UTC + Arc to time = {secondary_airport} LMT
{utc_time.strftime('%H:%M')} + {dep_arc_hours}hr {dep_arc_mins}m = {(utc_time + timedelta(hours=dep_arc_hours, minutes=dep_arc_mins)).strftime('%H:%M')} {date_formatted}, also expressed as {day_num:02d}{(utc_time + timedelta(hours=dep_arc_hours, minutes=dep_arc_mins)).strftime('%H%M')}"""
    
    return solution

def daylight_generate_3mark_solution(question_data: Dict) -> str:
    """Generate solution for 3-mark questions with graphs"""
    def format_coordinate(coord_str):
        if not coord_str:
            return "N/A"
        formatted = coord_str.replace('°', "'").replace('"', "").replace("'", "'")
        parts = formatted.split("'")
        if len(parts) >= 2:
            return f"{parts[0]}'{parts[1]}"
        return formatted
    
    def parse_longitude_components(long_str):
        clean_str = long_str.replace('°', "'").replace('"', '').replace("'", "'")
        parts = clean_str.split("'")
        if len(parts) >= 2:
            degrees = int(''.join(filter(str.isdigit, parts[0])))
            minutes = float(''.join(filter(lambda x: x.isdigit() or x == '.', parts[1])))
            return degrees, minutes
        return 150, 0
    
    def calculate_arc_to_time(degrees, minutes):
        total_minutes = degrees * 4 + (minutes * 4 / 60)
        hours = int(total_minutes // 60)
        mins = int(total_minutes % 60)
        return hours, mins
    
    departure_lat = format_coordinate(question_data.get("departure_lat", ""))
    departure_long = format_coordinate(question_data.get("departure_long", ""))
    arrival_lat = format_coordinate(question_data.get("arrival_lat", ""))
    arrival_long = format_coordinate(question_data.get("arrival_long", ""))
    
    date_str = question_data['date']
    if date_str:
        parts = date_str.split()
        if len(parts) >= 2:
            day = parts[0]
            month = parts[1]
            if day.endswith('1') and not day.endswith('11'):
                day_formatted = f"{day}st"
            elif day.endswith('2') and not day.endswith('12'):
                day_formatted = f"{day}nd"
            elif day.endswith('3') and not day.endswith('13'):
                day_formatted = f"{day}rd"
            else:
                day_formatted = f"{day}th"
            date_formatted = f"{day_formatted} {month}"
        else:
            date_formatted = date_str
    else:
        date_formatted = "N/A"
    
    bod_graph_html = ""
    eod_graph_html = ""
    if "departure_graph_img" in question_data and question_data["departure_graph_img"]:
        bod_graph_html = f'\nBOD Graph:\n<img src="/static/{question_data["departure_graph_img"].replace("./", "")}" alt="BOD Graph" style="max-width: 300px; height: auto; margin: 10px 0;">\n'
    if "arrival_graph_img" in question_data and question_data["arrival_graph_img"]:
        eod_graph_html = f'\nEOD Graph:\n<img src="/static/{question_data["arrival_graph_img"].replace("./", "")}" alt="EOD Graph" style="max-width: 300px; height: auto; margin: 10px 0;">\n'
    
    # Parse longitudes
    dep_long_degrees, dep_long_minutes = parse_longitude_components(question_data["departure_long"])
    arr_long_degrees, arr_long_minutes = parse_longitude_components(question_data["arrival_long"])
    
    # Calculate UTC times
    bod_time = datetime.strptime(question_data["BOD_time"], "%H:%M")
    eod_time = datetime.strptime(question_data["EOD_time"], "%H:%M")
    
    dep_arc_hours, dep_arc_mins = calculate_arc_to_time(dep_long_degrees, dep_long_minutes)
    arr_arc_hours, arr_arc_mins = calculate_arc_to_time(arr_long_degrees, arr_long_minutes)
    
    bod_utc = bod_time - timedelta(hours=dep_arc_hours, minutes=dep_arc_mins)
    eod_utc = eod_time - timedelta(hours=arr_arc_hours, minutes=arr_arc_mins)
    
    # Handle day rollover
    day_num = int(question_data['date'].split()[0])
    bod_utc_day = day_num
    eod_utc_day = day_num
    bod_day_str = ""
    eod_day_str = ""
    if bod_utc.hour > bod_time.hour:
        bod_utc_day -= 1
        bod_day_str = f" ({bod_utc_day}th {parts[1]})"
    if eod_utc.hour > eod_time.hour:
        eod_utc_day -= 1
        eod_day_str = f" ({eod_utc_day}th {parts[1]})"
    
    # Calculate duration
    if bod_utc_day == eod_utc_day:
        duration = eod_utc - bod_utc
        duration_str = f"{eod_utc.strftime('%H:%M')} - {bod_utc.strftime('%H:%M')} = {duration.seconds // 3600}hrs {(duration.seconds % 3600) // 60}mins"
    else:
        midnight = bod_utc.replace(hour=0, minute=0) + timedelta(days=1)
        part1 = midnight - bod_utc
        part2 = eod_utc - midnight.replace(hour=0, minute=0)
        duration = part1 + part2
        part1_hours = part1.seconds // 3600
        part1_mins = (part1.seconds % 3600) // 60
        part2_hours = part2.seconds // 3600
        part2_mins = (part2.seconds % 3600) // 60
        duration_str = f"{bod_utc.strftime('%H:%M')} on {bod_utc_day}th {parts[1]} to 00:00 on {day_num}th {parts[1]} = {part1_hours}hrs {part1_mins}mins\n+{part2_hours}hr {part2_mins}mins = {duration.seconds // 3600}hrs {(duration.seconds % 3600) // 60}mins"
    
    hours = duration.seconds // 3600
    minutes = (duration.seconds % 3600) // 60
    
    solution = f"""Parameters: 
{question_data['departure_airport']} {departure_lat} {departure_long}, {question_data['arrival_airport']} {arrival_lat} {arrival_long}, Date:{date_formatted}

Step 1. Calculate EOD {question_data['arrival_airport']} and BOD {question_data['departure_airport']}
BOD {question_data['departure_airport']}: {bod_time.strftime('%H%M')} LMT
EOD {question_data['arrival_airport']}: {eod_time.strftime('%H%M')} LMT
{bod_graph_html}{eod_graph_html}
Step 2: Convert LMT to UTC
{question_data['departure_airport']}: {dep_long_degrees}°{dep_long_minutes}'
{dep_long_degrees} x 4 = {dep_long_degrees * 4} = {dep_arc_hours}hrs {dep_arc_mins}mins
{bod_time.strftime('%H:%M')} - {dep_arc_hours}hrs {dep_arc_mins}mins = {bod_utc.strftime('%H:%M')} UTC{bod_day_str}
{question_data['arrival_airport']}: {arr_long_degrees}°{arr_long_minutes}'
{arr_long_degrees} x 4 = {arr_long_degrees * 4} = {arr_arc_hours}hrs {arr_arc_mins}mins
{eod_time.strftime('%H:%M')} - {arr_arc_hours}hrs {arr_arc_mins}mins = {eod_utc.strftime('%H:%M')} UTC{eod_day_str}

Step 3. Calculate time difference between UTCs
{duration_str}"""
    return solution

def daylight_generate_2mark_options_with_format(question_data: Dict, is_mcq: Optional[bool] = None) -> Dict:
    """Generate options for 2-mark BOD/EOD questions with specific format"""
    question_text = question_data["question"]
    minutes_offset = 0
    if "after" in question_text or "before" in question_text:
        match = re.search(r'(\d+)\s+minutes?\s+(after|before)', question_text)
        if match:
            minutes_offset = int(match.group(1))
    
    if is_mcq is None:
        is_mcq = random.choice([True, False])
    
    if question_data["type"] == "BOD":
        return daylight_generate_bod_options(question_data, minutes_offset, is_mcq)
    else:
        return daylight_generate_eod_options(question_data, minutes_offset, is_mcq)

@daylight_router.get("/daylight", response_class=HTMLResponse)
async def daylight_main_page(request: Request):
    """Serve the main daylight calculator page"""
    return templates.TemplateResponse("daylight.html", {"request": request})

@daylight_router.post("/daylight/generate")
async def daylight_generate_question(request: Request, mark_type: str = Form(...)):
    """Generate a random question based on mark selection"""
    questions_data = daylight_load_questions()
    
    if mark_type == "2":
        questions = questions_data.get("2_marks", [])
    else:
        questions = questions_data.get("3_marks", [])
    
    if not questions:
        return templates.TemplateResponse("daylight.html", {
            "request": request,
            "error": "No questions available"
        })
    
    selected_question = random.choice(questions)
    
    if mark_type == "2":
        question_options = daylight_generate_2mark_options(selected_question, None)
    else:
        question_options = daylight_generate_3mark_options(selected_question)
    
    return templates.TemplateResponse("daylight.html", {
        "request": request,
        "question": selected_question,
        "question_options": question_options,
        "mark_type": mark_type,
        "question_generated": True,
        "options": question_options.get("options", {}),
        "correct_answer": question_options.get("correct_answer", ""),
        "correct_option": question_options.get("correct", ""),
        "feedback": question_options.get("feedback", {})
    })

@daylight_router.post("/daylight/submit")
async def daylight_submit_answer(
    request: Request, 
    answer: str = Form(...), 
    mark_type: str = Form(...),
    is_mcq: str = Form(""),
    question_type: str = Form(""),
    question_date: str = Form(""),
    question_text: str = Form(""),
    bod_time: str = Form(""),
    eod_time: str = Form(""),
    bod_airport: str = Form(""),
    eod_airport: str = Form(""),
    bod_lat: str = Form(""),
    bod_long: str = Form(""),
    eod_lat: str = Form(""),
    eod_long: str = Form(""),
    departure_airport: str = Form(""),
    arrival_airport: str = Form(""),
    departure_lat: str = Form(""),
    departure_long: str = Form(""),
    arrival_lat: str = Form(""),
    arrival_long: str = Form(""),
    graph_img: str = Form(""),
    departure_graph_img: str = Form(""),
    arrival_graph_img: str = Form(""),
    option_A: str = Form(None),
    option_B: str = Form(None),
    option_C: str = Form(None),
    option_D: str = Form(None),
    correct_option: str = Form(None),
    correct_answer: str = Form(None)
):
    """Handle answer submission and provide feedback"""
    print(f"is_mcq received: '{is_mcq}'")
    print(f"Answer received: '{answer}'")
    print(f"Form data - options: A='{option_A}', B='{option_B}', C='{option_C}', D='{option_D}'")
    print(f"Form data - correct_option: '{correct_option}', correct_answer: '{correct_answer}'")
    
    question = {
        "type": question_type,
        "date": question_date,
        "question": question_text,
        "BOD_time": bod_time or None,
        "EOD_time": eod_time or None,
        "BOD_airport": bod_airport or None,
        "EOD_airport": eod_airport or None,
        "BOD_lat": bod_lat or None,
        "BOD_long": bod_long or None,
        "EOD_lat": eod_lat or None,
        "EOD_long": eod_long or None,
        "departure_airport": departure_airport or None,
        "arrival_airport": arrival_airport or None,
        "departure_lat": departure_lat or None,
        "departure_long": departure_long or None,
        "arrival_lat": arrival_lat or None,
        "arrival_long": arrival_long or None,
        "graph_img": graph_img or None,
        "departure_graph_img": departure_graph_img or None,
        "arrival_graph_img": arrival_graph_img or None
    }
    
    is_mcq_bool = is_mcq.lower() == 'true'
    
    if is_mcq_bool:
        # Build options from form data
        options = {}
        if option_A:
            options["A"] = option_A
        if option_B:
            options["B"] = option_B
        if option_C:
            options["C"] = option_C
        if option_D:
            options["D"] = option_D
        
        # Get the selected option text safely
        selected_option_text = options.get(answer, "")
        print(f"Selected option text: '{selected_option_text}'")
        
        # Check if correct
        is_correct = (selected_option_text == correct_answer)
        
        # Generate feedback based on option content
        if is_correct:
            feedback_message = "Good job!"
        else:
            # Default feedback
            feedback_message = "This option is incorrect"
            
            try:
                if mark_type == "3":
                    # 3-mark specific feedback
                    if "hrs" in selected_option_text and "mins" in selected_option_text:
                        # Get BOD and EOD times safely
                        bod_time_str = question.get("BOD_time")
                        eod_time_str = question.get("EOD_time")
                        
                        if bod_time_str and eod_time_str:
                            bod_time_obj = datetime.strptime(bod_time_str, "%H:%M")
                            eod_time_obj = datetime.strptime(eod_time_str, "%H:%M")
                            
                            # Calculate LMT difference (common error)
                            lmt_duration = eod_time_obj - bod_time_obj
                            if lmt_duration.total_seconds() < 0:
                                lmt_duration = timedelta(days=1) + lmt_duration
                            
                            lmt_hours = int(lmt_duration.total_seconds() // 3600)
                            lmt_minutes = int((lmt_duration.total_seconds() % 3600) // 60)
                            lmt_answer = f"{lmt_hours}hrs {lmt_minutes}mins"
                            
                            if selected_option_text == lmt_answer:
                                feedback_message = "This option is incorrect, you most likely did not account for the UTC difference"
                            else:
                                # Parse both options to determine error type
                                option_match = re.search(r'(\d+)hrs (\d+)mins', selected_option_text)
                                correct_match = re.search(r'(\d+)hrs (\d+)mins', correct_answer)
                                
                                if option_match and correct_match:
                                    option_total_mins = int(option_match.group(1)) * 60 + int(option_match.group(2))
                                    correct_total_mins = int(correct_match.group(1)) * 60 + int(correct_match.group(2))
                                    diff_mins = abs(option_total_mins - correct_total_mins)
                                    
                                    # Determine error type based on time difference
                                    if diff_mins > 60:  # More than 1 hour difference
                                        feedback_message = "This option is incorrect, check your longitude and time calculations"
                                    else:
                                        feedback_message = "This option is incorrect, you most likely swapped BOD and EOD for the airports"
                
                elif mark_type == "2":
                    # 2-mark specific feedback
                    if "UTC" in selected_option_text:
                        if question["type"] == "BOD":
                            feedback_message = "This option is incorrect, you most likely did not change UTC into LST"
                        else:  # EOD
                            feedback_message = "This option is incorrect, you most likely did not change UTC"
                    else:
                        # Check for minutes offset error
                        minutes_offset = 0
                        question_text = question.get("question", "")
                        if "after" in question_text or "before" in question_text:
                            match = re.search(r'(\d+)\s+minutes?\s+(after|before)', question_text)
                            if match:
                                minutes_offset = int(match.group(1))
                        
                        if minutes_offset > 0:
                            feedback_message = f"This option is incorrect, you most likely did not account for {minutes_offset} mins as per the question"
                        else:
                            feedback_message = "This option is incorrect"
            
            except Exception as e:
                print(f"Error in feedback generation: {e}")
                feedback_message = "This option is incorrect"
        
        # Create question_options structure
        question_options = {
            "options": options,
            "correct": correct_option,
            "correct_answer": correct_answer,
            "is_mcq": True,
            "feedback": {}
        }
        
        print(f"Selected answer: {answer}, option text: {selected_option_text}")
        print(f"Is correct: {is_correct}, feedback: {feedback_message}")
        
    else:
        # Text input handling
        is_correct = answer.upper().replace(" ", "") == correct_answer.upper().replace(" ", "")
        feedback_message = "Good job!" if is_correct else f"Incorrect. The correct answer is {correct_answer}"
        
        question_options = {
            "correct_answer": correct_answer,
            "is_mcq": False,
            "feedback": {}
        }
    
    try:
        solution = daylight_generate_solution(question, mark_type)
    except Exception as e:
        print(f"Error generating solution: {e}")
        solution = "Solution could not be generated."
    
    return templates.TemplateResponse("daylight.html", {
        "request": request,
        "question": question,
        "question_options": question_options,
        "mark_type": mark_type,
        "question_generated": True,
        "submitted": True,
        "is_correct": is_correct,
        "selected_answer": answer,
        "feedback_message": feedback_message,
        "solution": solution,
        "options": question_options.get("options", {}),
        "correct_answer": question_options.get("correct_answer", ""),
        "correct_option": question_options.get("correct", ""),
        "feedback": question_options.get("feedback", {})
    })

@daylight_router.post("/api/daylight")
async def api_daylight_complete_question(mark_type: str = Form(...)):
    """Generate a complete daylight question with options, feedback, correct answer, and solution"""
    try:
        questions_data = daylight_load_questions()
        
        if mark_type == "2":
            questions = questions_data.get("2_marks", [])
        else:
            questions = questions_data.get("3_marks", [])
        
        if not questions:
            return {
                "success": False,
                "error": "No questions available",
                "data": None
            }
        
        selected_question = random.choice(questions)
        
        # Generate question options with feedback
        if mark_type == "2":
            question_options = daylight_generate_2mark_options(selected_question, None)
        else:
            question_options = daylight_generate_3mark_options(selected_question)
        
        # Generate solution
        try:
            solution = daylight_generate_solution(selected_question, mark_type)
        except Exception as e:
            print(f"Error generating solution: {e}")
            solution = "Solution could not be generated."
        
        # For 2-mark questions, we need to extract feedback from the generation process
        feedback_mapping = {}
        if mark_type == "2" and question_options.get("is_mcq", False):
            # Get feedback from the options generation
            feedback_mapping = question_options.get("feedback", {})
        elif mark_type == "3" and question_options.get("is_mcq", False):
            # For 3-mark questions, generate feedback based on option content
            options = question_options.get("options", {})
            correct_answer = question_options.get("correct_answer", "")
            
            for option_letter, option_text in options.items():
                if option_text == correct_answer:
                    feedback_mapping[option_letter] = "Good job!"
                else:
                    # Generate specific feedback based on option analysis
                    if "hrs" in option_text and "mins" in option_text:
                        # Get BOD and EOD times for comparison
                        bod_time_str = selected_question.get("BOD_time")
                        eod_time_str = selected_question.get("EOD_time")
                        
                        if bod_time_str and eod_time_str:
                            bod_time_obj = datetime.strptime(bod_time_str, "%H:%M")
                            eod_time_obj = datetime.strptime(eod_time_str, "%H:%M")
                            
                            # Calculate LMT difference (common error)
                            lmt_duration = eod_time_obj - bod_time_obj
                            if lmt_duration.total_seconds() < 0:
                                lmt_duration = timedelta(days=1) + lmt_duration
                            
                            lmt_hours = int(lmt_duration.total_seconds() // 3600)
                            lmt_minutes = int((lmt_duration.total_seconds() % 3600) // 60)
                            lmt_answer = f"{lmt_hours}hrs {lmt_minutes}mins"
                            
                            if option_text == lmt_answer:
                                feedback_mapping[option_letter] = "This option is incorrect, you most likely did not account for the UTC difference"
                            else:
                                # Parse both options to determine error type
                                option_match = re.search(r'(\d+)hrs (\d+)mins', option_text)
                                correct_match = re.search(r'(\d+)hrs (\d+)mins', correct_answer)
                                
                                if option_match and correct_match:
                                    option_total_mins = int(option_match.group(1)) * 60 + int(option_match.group(2))
                                    correct_total_mins = int(correct_match.group(1)) * 60 + int(correct_match.group(2))
                                    diff_mins = abs(option_total_mins - correct_total_mins)
                                    
                                    if diff_mins > 60:
                                        feedback_mapping[option_letter] = "This option is incorrect, check your longitude and time calculations"
                                    else:
                                        feedback_mapping[option_letter] = "This option is incorrect, you most likely swapped BOD and EOD for the airports"
                                else:
                                    feedback_mapping[option_letter] = "This option is incorrect"
                        else:
                            feedback_mapping[option_letter] = "This option is incorrect"
                    else:
                        feedback_mapping[option_letter] = "This option is incorrect"
        
        # Structure the complete response data
        response_data = {
            # Question details
            "mark_type": mark_type,
            "question_type": selected_question.get("type", ""),
            "question_text": selected_question.get("question", ""),
            "question_date": selected_question.get("date", ""),
            
            # Question data
            "question_data": {
                "airports": {
                    "bod_airport": selected_question.get("BOD_airport", ""),
                    "eod_airport": selected_question.get("EOD_airport", ""),
                    "departure_airport": selected_question.get("departure_airport", ""),
                    "arrival_airport": selected_question.get("arrival_airport", "")
                },
                "coordinates": {
                    "bod_lat": selected_question.get("BOD_lat", ""),
                    "bod_long": selected_question.get("BOD_long", ""),
                    "eod_lat": selected_question.get("EOD_lat", ""),
                    "eod_long": selected_question.get("EOD_long", ""),
                    "departure_lat": selected_question.get("departure_lat", ""),
                    "departure_long": selected_question.get("departure_long", ""),
                    "arrival_lat": selected_question.get("arrival_lat", ""),
                    "arrival_long": selected_question.get("arrival_long", "")
                },
                "times": {
                    "bod_time": selected_question.get("BOD_time", ""),
                    "eod_time": selected_question.get("EOD_time", "")
                },
                "images": {
                    "graph_img": selected_question.get("graph_img", ""),
                    "departure_graph_img": selected_question.get("departure_graph_img", ""),
                    "arrival_graph_img": selected_question.get("arrival_graph_img", "")
                }
            },
            
            # Options and answers
            "is_mcq": question_options.get("is_mcq", False),
            "options": question_options.get("options", {}),
            "correct_answer": question_options.get("correct_answer", ""),
            "correct_option": question_options.get("correct", ""),
            
            # Feedback for each option
            "option_feedback": feedback_mapping,
            
            # Solution
            "solution": solution
        }
        
        return {
            "success": True,
            "error": None,
            "data": response_data
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"An error occurred while generating the complete question: {str(e)}",
            "data": None
        }