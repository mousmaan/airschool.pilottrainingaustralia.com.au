from fastapi import APIRouter, Request, Body, Form, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional, Dict, Any, Union
import random
import ast
import json
import os

# FastAPI router setup
time_router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Pydantic models for request validation
class GenerateQuestionRequest(BaseModel):
    marks: Optional[int] = 1

class CheckAnswerRequest(BaseModel):
    question_type: str
    answer: Optional[str] = None
    correct: Optional[str] = None
    question_marks: Optional[int] = 1
    answer_time: Optional[str] = None
    answer_date: Optional[int] = None
    utc_hour: Optional[int] = None
    utc_min: Optional[int] = None
    utc_date: Optional[int] = None
    feedback_map: Optional[str] = None

class SolutionRequest(BaseModel):
    solution: Optional[str] = None
    lon_deg: Optional[int] = None
    is_east: Optional[str] = None
    lmt_hour: Optional[int] = None
    lmt_min: Optional[int] = None
    utc_hour: Optional[int] = None
    utc_min: Optional[int] = None
    utc_date: Optional[int] = None
    lmt_date: Optional[int] = None

# Data loader function
def time_load_airport_data():
    # Get the controller directory (__file__ will be in controller folder)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # Go up one level to project directory
    project_dir = os.path.dirname(script_dir)
    # Form path to data/time_data.txt
    data_path = os.path.join(project_dir, "data", "time_data.txt")
    
    with open(data_path, "r") as f:
        content = f.read()
        airports = ast.literal_eval(content.replace("airports =", "", 1).strip())
    return airports


# Arc to Time conversion table (from your image)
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




def time_parse_lat_lon(lat_str, lon_str):
    print(f"=== DEBUG parse_lat_lon ===")
    print(f"Input: lat_str='{lat_str}', lon_str='{lon_str}'")
    
    # Parse latitude (DDMM format) - 4 digits + direction
    lat_deg = int(lat_str[:2])
    lat_min = int(lat_str[2:4]) 
    lat_dir = lat_str[4]
    
    # Parse longitude (DDDMM format) - 5 digits + direction
    lon_deg = int(lon_str[:3])
    lon_min = int(lon_str[3:5])
    lon_dir = lon_str[-1]  # Take the LAST character for direction
    
    print(f"Parsed latitude: deg={lat_deg}, min={lat_min}, dir='{lat_dir}'")
    print(f"Parsed longitude: deg={lon_deg}, min={lon_min}, dir='{lon_dir}'")
    
    # Convert to decimal degrees for calculations
    latitude = lat_deg + lat_min/60
    longitude = lon_deg + lon_min/60
    
    print(f"Decimal degrees: lat={latitude}, lon={longitude}")
    
    # Format as DD° ONLY (no minutes shown as per client requirement)
    lat_formatted = f"{lat_deg}°{lat_dir}"
    lon_formatted = f"{lon_deg}°{lon_dir}"
    
    print(f"Formatted: lat_formatted='{lat_formatted}', lon_formatted='{lon_formatted}'")
    
    # Apply direction signs for calculations
    if lat_dir == 'S':
        latitude = -latitude
    if lon_dir == 'W':
        longitude = -longitude
    
    print(f"Final signed coordinates: latitude={latitude}, longitude={longitude}")
    print(f"lon_deg for calculations: {lon_deg}, is_east: {lon_dir == 'E'}")
    print(f"=== END DEBUG ===")
    
    return lat_formatted, lon_formatted, latitude, longitude, lon_deg, (lon_dir == 'E')

def time_get_arc_to_time(lon_deg):
    """Get arc to time conversion from table"""
    if lon_deg in ARC_TO_TIME:
        return ARC_TO_TIME[lon_deg]["hours"], ARC_TO_TIME[lon_deg]["mins"]
    else:
        # Fallback calculation if not in table
        total_mins = lon_deg * 4
        hours = int(total_mins // 60)
        mins = int(total_mins % 60)
        return hours, mins

def time_lmt_to_utc(lmt_hour, lmt_min, lmt_date, lon_deg, is_east=True):
    """Convert LMT to UTC using proper East/West rules"""
    offset_hours, offset_mins = time_get_arc_to_time(lon_deg)
    
    # Convert to minutes for easier calculation
    lmt_total_mins = lmt_hour * 60 + lmt_min
    offset_total_mins = offset_hours * 60 + offset_mins
    
    if is_east:
        # East means "ahead" of UTC, so UTC = LMT - offset
        utc_total_mins = lmt_total_mins - offset_total_mins
    else:
        # West means "behind" UTC, so UTC = LMT + offset
        utc_total_mins = lmt_total_mins + offset_total_mins
    
    # Handle day changes
    utc_date = lmt_date
    if utc_total_mins < 0:
        utc_total_mins += 1440  # Add 24 hours
        utc_date -= 1  # Previous day
    elif utc_total_mins >= 1440:
        utc_total_mins -= 1440  # Subtract 24 hours
        utc_date += 1  # Next day
    
    utc_hour = int(utc_total_mins // 60)
    utc_min = int(utc_total_mins % 60)
    
    return utc_hour, utc_min, utc_date

def time_clamp_day(d: int) -> int:
    """Ensure day stays within valid multiples of 5 (5, 10, 15, 20, 25)"""
    valid_days = [5, 10, 15, 20, 25]
    # Find the closest valid day
    closest = min(valid_days, key=lambda x: abs(x - d))
    return closest

def time_gen_mcq_options(correct_hour, correct_min, correct_date, lmt_hour, lmt_min, lmt_date, lon_deg, is_east):
    """Generate MCQ options for 1-mark questions with specific patterns"""
    print("=== DEBUG gen_mcq_options (1-mark) ===")
    print(f"Correct UTC: {correct_hour:02d}{correct_min:02d} on {correct_date} January")
    print(f"Original LMT: {lmt_hour:02d}{lmt_min:02d} on {lmt_date} January")
    
    # a) Correct answer
    optA = (correct_hour, correct_min, correct_date)

    # b) Correct time, forgot to roll back the date (use original LMT date)
    optB = (correct_hour, correct_min, lmt_date)

    # c) Wrong +/- (added instead of subtracted, or vice versa)
    offset_hours, offset_mins = time_get_arc_to_time(lon_deg)
    lmt_total = lmt_hour * 60 + lmt_min
    offset_total = offset_hours * 60 + offset_mins
    
    # Do the opposite calculation
    wrong_total = lmt_total + offset_total if is_east else lmt_total - offset_total

    wrong_date = lmt_date
    if wrong_total < 0:
        wrong_total += 1440
        wrong_date -= 1
    elif wrong_total >= 1440:
        wrong_total -= 1440
        wrong_date += 1
    
    wrong_hour = int(wrong_total // 60)
    wrong_min = int(wrong_total % 60)
    optC = (wrong_hour, wrong_min, wrong_date)

    # d) Correct time, wrong date (+2 or -2 days from correct)
    date_offset = random.choice([2, -2])
    optD_date = correct_date + date_offset
    optD = (correct_hour, correct_min, optD_date)

    # Ensure B differs from A if there was no date change
    if optB == optA:
        new_date = lmt_date + 1 if lmt_date < 25 else lmt_date - 1
        optB = (correct_hour, correct_min, new_date)

    print("Options generated (1-mark):")
    print(f" a) {time_format_option(optA)} (CORRECT)")
    print(f" b) {time_format_option(optB)} (forgot date change)")
    print(f" c) {time_format_option(optC)} (wrong +/- calculation)")
    print(f" d) {time_format_option(optD)} (wrong date ±2)")
    print("=== END DEBUG gen_mcq_options ===")

    # Format options for UI
    options = [
        ("a", f"A. {time_format_option(optA)}"),
        ("b", f"B. {time_format_option(optB)}"),
        ("c", f"C. {time_format_option(optC)}"),
        ("d", f"D. {time_format_option(optD)}"),
    ]

    return options

def time_format_time(hour, minute):
    return f"{hour:02d}{minute:02d}"

def time_format_option(opt):
    h, m, d = opt
    return f"{h:02d}{m:02d} on {d} January"

def time_feedback_text(option):
    fb = {
        "a": "Good job!",
        "b": "This option is incorrect, you most likely did not account for the change in date",
        "c": "This option is incorrect, you most likely added/subtracted Arc to Time incorrectly",
        "d": "This option is incorrect."
    }
    return fb.get(option, "")

#------------------------------------2 marks------------------------------------

# DST and State Configuration
DST_STATES = {"NSW", "VIC", "SA", "TAS", "ACT"}
NON_DST_STATES = {"QLD", "NT", "WA"}

STATE_STD_OFFSET_MIN = {
    "WA": 480,    # UTC+8:00
    "NT": 570,    # UTC+9:30
    "SA": 570,    # UTC+9:30
    "QLD": 600,   # UTC+10:00
    "NSW": 600,   # UTC+10:00
    "VIC": 600,   # UTC+10:00
    "TAS": 600,   # UTC+10:00
    "ACT": 600,   # UTC+10:00
}

STATE_NAME = {
    "WA": "Western Australia",
    "NT": "Northern Territory", 
    "SA": "South Australia",
    "QLD": "Queensland",
    "NSW": "New South Wales",
    "VIC": "Victoria",
    "TAS": "Tasmania",
    "ACT": "Australian Capital Territory",
}

# Helper Functions
def time_parse_ddmmh(coord: str):
    """Parse DDMM or DDDMM coordinate string with hemisphere"""
    if len(coord) == 5:
        d = int(coord[:2])
        m = int(coord[2:4])
        h = coord[-1]
    else:
        d = int(coord[:3])
        m = int(coord[3:5])
        h = coord[-1]
    return d, m, h

def time_fmt_deg_min_hem(d, m, h):
    """Format coordinates as DD° MM'H"""
    return f"{d}° {m:02d}'{h}"

def time_arc_to_time_minutes_from_deg(lon_deg: int) -> int:
    """Get arc-to-time offset in minutes using table or fallback"""
    if lon_deg in ARC_TO_TIME:
        return ARC_TO_TIME[lon_deg]["hours"]*60 + ARC_TO_TIME[lon_deg]["mins"]
    return lon_deg * 4

def time_minutes_add_clock(hhmm: str, delta_min: int, date_d: int):
    """Add/subtract minutes from HHMM time, handle day rollover"""
    h = int(hhmm[:2])
    m = int(hhmm[2:])
    t = h*60 + m + delta_min
    d = date_d
    
    while t < 0:
        t += 1440
        d -= 1
    while t >= 1440:
        t -= 1440
        d += 1
        
    nh = t // 60
    nm = t % 60
    
    return f"{nh:02d}{nm:02d}", d

import datetime as _dt

def time_first_sunday(year: int, month: int) -> _dt.date:
    """Find first Sunday of given month/year"""
    d = _dt.date(year, month, 1)
    shift = (6 - d.weekday()) % 7
    return d + _dt.timedelta(days=shift)

def time_is_dst_active_au(d: _dt.date) -> bool:
    """Check if date falls within Australian DST season"""
    start = time_first_sunday(d.year, 10)    # First Sunday Oct
    end = time_first_sunday(d.year+1, 4)     # First Sunday Apr next year
    if d >= start:
        return True
    return d < end

def time_tz_offset_for_state_minutes(state: str, date_local: _dt.date, force_trick_phrase: bool) -> tuple[int, bool]:
    """Get timezone offset and DST status for Australian state"""
    std = STATE_STD_OFFSET_MIN[state]
    if state in DST_STATES and time_is_dst_active_au(date_local) and not force_trick_phrase:
        return std + 60, True
    return std, False

def time_month_name(mon: int) -> str:
    """Convert month number to name"""
    months = ["January","February","March","April","May","June",
              "July","August","September","October","November","December"]
    return months[mon-1]

def time_ordinal(d: int) -> str:
    """Convert day number to ordinal (5th, 10th, 15th, etc.)"""
    if d == 5:
        return "5th"
    elif d == 10:
        return "10th"
    elif d == 15:
        return "15th"
    elif d == 20:
        return "20th"
    elif d == 25:
        return "25th"
    else:
        return f"{d}th"  # Fallback

def time_pick_date_day():
    """Pick random date from allowed values"""
    return random.choice([5, 10, 15, 20, 25])

# Time Conversion Functions
def time_lmt_to_utc_hhmm_date(hhmm: str, date_d: int, lon_deg: int, is_east_longitude: bool):
    """Convert LMT to UTC: UTC = LMT - offset if E; UTC = LMT + offset if W"""
    offset = time_arc_to_time_minutes_from_deg(lon_deg)
    delta = -offset if is_east_longitude else +offset
    return time_minutes_add_clock(hhmm, delta, date_d)

def time_utc_to_lmt_hhmm_date(hhmm: str, date_d: int, lon_deg: int, is_east_longitude: bool):
    """Convert UTC to LMT: LMT = UTC + offset if E; LMT = UTC - offset if W"""
    offset = time_arc_to_time_minutes_from_deg(lon_deg)
    delta = +offset if is_east_longitude else -offset
    return time_minutes_add_clock(hhmm, delta, date_d)

# Template A: Australian LMT to LST with DST - FIXED OPTIONS
def time_build_2mark_template_A(airports: dict):
    """Generate Template A: LMT at Australian airport -> LST in target state"""
    # Select origin airport from data.txt
    ap_id = random.choice(list(airports.keys()))
    ap = airports[ap_id]
    nameA = ap["name"]
    stateA = ap["state"]
    
    # Parse coordinates
    latd, latm, lath = time_parse_ddmmh(ap["lat"])
    lond, lonm, lonh = time_parse_ddmmh(ap["lon"])
    is_east_long = (lonh == "E")
    lon_deg_for_offset = lond

    # Select target state
    target_state = random.choice(list(STATE_STD_OFFSET_MIN.keys()))

    # Generate time and date
    D = time_pick_date_day()
    month = 1  # January like sample
    Y = 2026
    hh = random.choice([0, 1, 2, 6, 10, 12, 14, 16, 18, 20, 22])
    mm = random.choice([0, 10, 20, 30, 40, 50])
    LMT = f"{hh:02d}{mm:02d}"

    # Decide on DST phrasing and trick logic
    include_dst_phrase = random.choice([True, False])
    today = _dt.date(Y, month, D)
    trick_phrase = False
    
    if include_dst_phrase:
        if target_state in NON_DST_STATES:
            trick_phrase = True
        elif not time_is_dst_active_au(today):
            trick_phrase = True

    # Calculate correct answer
    UTC, dUTC = time_lmt_to_utc_hhmm_date(LMT, D, lon_deg_for_offset, is_east_long)
    offset_min, dst_used = time_tz_offset_for_state_minutes(target_state, today, force_trick_phrase=trick_phrase)
    LST, dLST = time_minutes_add_clock(UTC, offset_min, dUTC)

    # FIXED: Generate distractor options according to your specification
    # a) Correct answer
    optA = (LST, dLST)
    
    # b) Wrong date ±1 day
    wrong_date_b = dLST + random.choice([-1, +1])
    optB = (LST, wrong_date_b)
    
    # c) Student did LMT + Arc to Time instead of LMT - Arc to Time
    wrong_first_delta = (+time_arc_to_time_minutes_from_deg(lon_deg_for_offset) if is_east_long 
                        else -time_arc_to_time_minutes_from_deg(lon_deg_for_offset))
    wrong_UTC, wrong_dUTC = time_minutes_add_clock(LMT, wrong_first_delta, D)
    wrong_LST_c, wrong_dLST_c = time_minutes_add_clock(wrong_UTC, offset_min, wrong_dUTC)
    optC = (wrong_LST_c, wrong_dLST_c)
    
    # d) Did not account for daylight saving
    if (target_state in DST_STATES) and time_is_dst_active_au(today) and not trick_phrase:
        # Correct answer used DST, distractor forgot DST (-60 min)
        wrong_LST_d, wrong_dLST_d = time_minutes_add_clock(LST, -60, dLST)
        optD = (wrong_LST_d, wrong_dLST_d)
        D_description = "did not account for daylight saving"
    else:
        # Correct answer didn't use DST, distractor incorrectly added DST (+60 min)
        wrong_LST_d, wrong_dLST_d = time_minutes_add_clock(LST, +60, dLST)
        optD = (wrong_LST_d, wrong_dLST_d)
        D_description = "incorrectly added daylight saving"

    # Build question text
    loc_text = f"{time_fmt_deg_min_hem(latd,latm,lath)} {time_fmt_deg_min_hem(lond,lonm,lonh)}"
    month_name_str = time_month_name(month)
    dst_phrase = " during daylight saving time" if include_dst_phrase else ""
    target_state_name = STATE_NAME[target_state]
    
    question_text = (f"If LMT at {nameA} ({loc_text}) is {LMT} on {D} {month_name_str}, "
                    f"what will be the LST in {target_state_name}{dst_phrase}?")

    # Format options
    def opt_to_text(time_date_tuple):
        t, d = time_date_tuple
        return f"{t} on the {time_ordinal(d)} {month_name_str}"

    options = [
        ("a", f"A. {opt_to_text(optA)}"),    # Correct
        ("b", f"B. {opt_to_text(optB)}"),    # Right time, wrong date
        ("c", f"C. {opt_to_text(optC)}"),    # Wrong +/- calculation
        ("d", f"D. {opt_to_text(optD)}"),    # DST error
    ]
    
    feedback_map = {
        "a": "Good job!",
        "b": "This option is incorrect, you most likely did not account for the change in date",
        "c": "This option is incorrect, you most likely added/subtracted Arc to Time incorrectly", 
        "d": "This option is incorrect, you most likely did not account for daylight saving"
    }
        
    # Build solution text (same as before)
    a2t_min = time_arc_to_time_minutes_from_deg(lon_deg_for_offset)
    a2t_h = a2t_min // 60
    a2t_m = a2t_min % 60
    sign_word = "-" if is_east_long else "+"

    solu_lines = []
    solu_lines.append("Convert LMT to UTC")
    solu_lines.append(f"Arc to Time = {a2t_h}hr {a2t_m:02d} mins ({lond}°+{lonm:02d}') ≈ {a2t_h}hr {a2t_m:02d}mins")
    solu_lines.append(f"UTC = {LMT} {sign_word} {a2t_h}hrs {a2t_m:02d}mins")
    
    inter1, inter1d = time_minutes_add_clock(LMT, -a2t_min if is_east_long else +a2t_min, D)
    prev_next = ("previous day" if inter1d < D else 
                "next day" if inter1d > D else "same day")
    solu_lines.append(f"= {inter1[:2]}:{inter1[2:]} on the {time_ordinal(inter1d)} {month_name_str} ({prev_next})")

    base_std = STATE_STD_OFFSET_MIN[target_state]
    base_h = base_std // 60
    base_m = base_std % 60
    
    tz_name = ("AEST" if target_state in {"NSW","VIC","QLD","TAS","ACT"} 
              else STATE_NAME[target_state])
    solu_lines.append(f"Convert UTC To {tz_name} (standard)")
    solu_lines.append(f"Local standard = UTC + {base_h} hrs {base_m:02d} mins")
    
    inter2, inter2d = time_minutes_add_clock(inter1, base_std, inter1d)
    solu_lines.append(f"{inter1[:2]}:{inter1[2:]} + {base_h:02d}:{base_m:02d} = "
                     f"{inter2[:2]}:{inter2[2:]} on the {time_ordinal(inter2d)} {month_name_str}")

    if dst_used:
        solu_lines.append("Add daylight saving time")
        inter3, inter3d = time_minutes_add_clock(inter2, 60, inter2d)
        solu_lines.append(f"{inter2[:2]}:{inter2[2:]} + 1 hr = "
                         f"{inter3[:2]}:{inter3[2:]} on the {time_ordinal(inter3d)} {month_name_str}")
        final_t, final_d = inter3, inter3d
    else:
        final_t, final_d = inter2, inter2d

    solu_lines.append(f"Answer: {final_t} on the {time_ordinal(final_d)} {month_name_str}")
    solution_text = "\n".join(solu_lines)

    meta = {
        "template": "A",
        "origin_name": nameA,
        "target_state": target_state,
        "lmt": LMT,
        "date": D,
        "month": month,
        "dst_used": dst_used,
        "trick": trick_phrase,
    }

    return question_text, options, feedback_map, solution_text, meta, "a" 

# Template B: Global F to G conversion - FIXED OPTIONS
def time_build_2mark_template_B():
    """Generate Template B: LMT at F -> LMT at G (global, no DST)"""
    
    def rand_lat():
        """Generate random latitude within 40N to 45S"""
        if random.choice([True, False]):
            # North: 40-45N
            d = random.randint(40, 45)
            m = random.randint(0, 59)
            h = 'N'
        else:
            # South: 0-45S  
            d = random.randint(0, 45)
            m = random.randint(0, 59)
            h = 'S'
        return d, m, h
    
    def rand_lon():
        """Generate random longitude within 160W to 160E"""
        if random.choice([True, False]):
            d = random.randint(0, 160)
            m = random.randint(0, 59)
            h = 'E'
        else:
            d = random.randint(0, 160)
            m = random.randint(0, 59)
            h = 'W'
        return d, m, h

    # Generate F and G coordinates
    latF_d, latF_m, latF_h = rand_lat()
    lonF_d, lonF_m, lonF_h = rand_lon()
    latG_d, latG_m, latG_h = rand_lat()
    lonG_d, lonG_m, lonG_h = rand_lon()

    # Avoid trivial case where both longitudes are 0
    if lonF_d == 0 and lonG_d == 0:
        lonF_d = 20

    # Generate time and date
    D = random.choice([5, 10, 15, 20, 25])
    month = random.choice(list(range(1, 13)))
    hh = random.choice([6, 10, 14, 18])
    mm = random.choice([0, 10, 20, 30, 40, 50])
    LMT_F = f"{hh:02d}{mm:02d}"

    is_E_F = (lonF_h == 'E')
    is_E_G = (lonG_h == 'E')

    # Calculate correct answer: F -> UTC -> G
    UTC, dUTC = time_lmt_to_utc_hhmm_date(LMT_F, D, lonF_d, is_E_F)
    LMT_G, dG = time_utc_to_lmt_hhmm_date(UTC, dUTC, lonG_d, is_E_G)

    # FIXED: Generate distractor options according to your specification
    # a) UTC (incomplete conversion - stopped at UTC, didn't convert to LMT at G)
    optA = (UTC, dUTC)
    
    # b) Wrong sign in step 2 - added UTC + Arc to Time instead of subtracting
    wrong_delta = (-time_arc_to_time_minutes_from_deg(lonG_d) if is_E_G 
                  else +time_arc_to_time_minutes_from_deg(lonG_d))
    optB_time, optB_date = time_minutes_add_clock(UTC, wrong_delta, dUTC)
    optB = (optB_time, optB_date)
    
    # c) Random plausible (±2hrs from correct, ±1 day)
    rand_delta = random.choice([-120, -90, -60, +60, +90, +120])
    optC_time, optC_date = time_minutes_add_clock(LMT_G, rand_delta, dG)
    optC_date += random.choice([-1, 0, +1])
    optC = (optC_time, optC_date)
    
    # d) Correct answer
    optD = (LMT_G, dG)

    # Build question text
    month_name_str = time_month_name(month)
    stem = (f"The LMT at F ({time_fmt_deg_min_hem(latF_d,latF_m,latF_h)} "
           f"{time_fmt_deg_min_hem(lonF_d,lonF_m,lonF_h)}) is {LMT_F} on {D} {month_name_str}, "
           f"the LMT at G ({time_fmt_deg_min_hem(latG_d,latG_m,latG_h)} "
           f"{time_fmt_deg_min_hem(lonG_d,lonG_m,lonG_h)}) is:")

    def tline(time_date_tuple):
        t, d = time_date_tuple
        return f"{t} on {d} {month_name_str}"

    options = [
        ("a", f"A. {tline(optA)}"),  # UTC (incomplete)
        ("b", f"B. {tline(optB)}"),  # Wrong sign in step 2
        ("c", f"C. {tline(optC)}"),  # Random plausible
        ("d", f"D. {tline(optD)}"),  # Correct
    ]

    feedback_map = {
        "a": "This option is incorrect, you most likely did not complete the conversion (this is UTC, not LMT at G)",
        "b": "This option is incorrect, you most likely added UTC + Arc to Time instead of subtracting",
        "c": "This option is incorrect.",
        "d": "Good job!",
    }

    # Build solution text
    a2tF = time_arc_to_time_minutes_from_deg(lonF_d)
    a2tF_h = a2tF // 60
    a2tF_m = a2tF % 60
    
    a2tG = time_arc_to_time_minutes_from_deg(lonG_d)
    a2tG_h = a2tG // 60
    a2tG_m = a2tG % 60

    solu = []
    solu.append("Parameters:")
    solu.append(f"F:{lonF_d}°{lonF_h}")
    solu.append(f"G:{lonG_d}°{lonG_h}")
    solu.append(f"Date: {D} {month_name_str}")
    solu.append("Step 1. Convert LMT at F to UTC")
    solu.append(f"1° of {'E' if is_E_F else 'W'} = {'+' if is_E_F else '-'}4 mins")
    solu.append(f"{lonF_d} x 4 = {a2tF} mins = {a2tF_h}hrs {a2tF_m:02d} mins")
    
    if is_E_F:
        solu.append(f"UTC = {LMT_F} - {a2tF_h}hr {a2tF_m:02d} mins")
    else:
        solu.append(f"UTC = {LMT_F} + {a2tF_h}hr {a2tF_m:02d} mins")
    
    solu.append(f"= {UTC[:2]}:{UTC[2:]} ({dUTC} {month_name_str})")
    solu.append("Step 2: Convert UTC to LMT at G")
    solu.append(f"1° of {'W' if not is_E_G else 'E'} = {'-' if not is_E_G else '+'}4 mins")
    solu.append(f"{lonG_d} x 4 = {a2tG} mins = {a2tG_h}hr {a2tG_m:02d} mins")
    solu.append("Therefore LMT at G =")
    
    plusminus = "+" if is_E_G else "-"
    note = "(we are subtracting because it is °W, if it was °E then we would add)" if not is_E_G else ""
    solu.append(f"UTC at F {plusminus} {a2tG_h}hr {a2tG_m:02d} mins {note}")
    solu.append(f"= {LMT_G[:2]}:{LMT_G[2:]} on {dG} {month_name_str}")
    
    solution_text = "\n".join(solu)

    meta = {
        "template": "B",
        "LMT_F": LMT_F,
        "date": D,
        "month": month,
        "UTC": UTC,
        "LMT_G": LMT_G,
    }

    return stem, options, feedback_map, solution_text, meta, "d" 

# Updated check-answer function for 2-mark questions
def time_feedback_text_2mark(answer: str, feedback_map: dict) -> str:
    """Get feedback text for 2-mark questions using stored feedback map"""
    return feedback_map.get(answer, "This option is incorrect.")

def time_shuffle_options(options, feedback_map, correct_key):
    import random

    # Compose a list of (orig_key, text, feedback) tuples
    composed = []
    for i, (key, text) in enumerate(options):
        composed.append((key, text, feedback_map[key.lower()]))  # Ensure lowercase lookup

    random.shuffle(composed)

    # Backend uses lowercase keys for consistency
    letters = ['a', 'b', 'c', 'd']  # lowercase for backend
    shuffled_options = []
    shuffled_feedback_map = {}
    new_correct_key = None

    for i, (orig_key, text, feedback) in enumerate(composed):
        # Remove old letter, add UPPERCASE letter to display text
        cleaned_text = text.split('. ', 1)[1] if '. ' in text else text
        display_text = f"{letters[i].upper()}. {cleaned_text}"  # UPPERCASE for display
        
        # Store with lowercase key but uppercase display
        shuffled_options.append((letters[i], display_text))  # key=lowercase, text=uppercase
        shuffled_feedback_map[letters[i]] = feedback
        
        if orig_key.lower() == correct_key.lower():
            new_correct_key = letters[i]  # lowercase

    return shuffled_options, shuffled_feedback_map, new_correct_key

# ---------------------- FASTAPI ROUTES ----------------------

@time_router.get("/time", response_class=HTMLResponse)
async def time_home(request: Request):
    return templates.TemplateResponse("time.html", {"request": request, "question": None})

@time_router.post("/time/generate-question")
async def time_generate_question(
    request: Request,
    marks: Optional[int] = Form(1)
):
    # Handle both JSON and form data
    is_api_request = False
    try:
        # Try to get JSON data
        content_type = request.headers.get('content-type', '')
        if 'application/json' in content_type:
            body = await request.body()
            data = json.loads(body)
            marks = int(data.get("marks", marks))
            is_api_request = True
    except:
        # Fall back to form data
        form = await request.form()
        marks = int(form.get("marks", marks))
        is_api_request = False
    
    airports = time_load_airport_data()
    
    if marks == 2:
        # Handle 2-mark questions
        template_choice = random.choices(["A","B"], weights=[3,2], k=1)[0]
        if template_choice == "A":
            q_text, options, feedback_map, solution_text, meta, correct_key = time_build_2mark_template_A(airports)
        else:
            q_text, options, feedback_map, solution_text, meta, correct_key = time_build_2mark_template_B()

        # Shuffle options ONCE here
        shuffled_options, shuffled_feedback_map, new_correct_key = time_shuffle_options(options, feedback_map, correct_key)

        meta["feedback_map"] = shuffled_feedback_map
        meta["solution"] = solution_text

        question_payload = {
            "tag": "2 Marks -- Time",
            "question": q_text,
            "options": shuffled_options,
            "type": "mcq",
            "correct": new_correct_key,
            "meta": meta
        }

        if is_api_request:
            return JSONResponse(content=question_payload)
        else:
            return templates.TemplateResponse("time.html", {"request": request, "question": question_payload})
    
    # Handle 1-mark questions
    airport_id = random.choice(list(airports.keys()))
    ap = airports[airport_id]
    lat_str, lon_str = ap["lat"], ap["lon"]
    
    lat_formatted, lon_formatted, lat_decimal, lon_decimal, lon_deg, is_east = time_parse_lat_lon(lat_str, lon_str)
    location = "X"
    
    lmt_hour = random.randint(0, 23)
    lmt_min = random.choice([0, 10, 20, 30, 40, 50])
    lmt_date = random.choice([5, 10, 15, 20, 25])
    
    utc_hour, utc_min, utc_date = time_lmt_to_utc(lmt_hour, lmt_min, lmt_date, lon_deg, is_east)
    
    if marks == 1:
        qtype = random.choice(["mcq", "typein"])
    else:
        qtype = "mcq"
    
    lmt_str = time_format_time(lmt_hour, lmt_min)
    
    if qtype == "mcq":
        question_text = f"If LMT at {location} ({lat_formatted} {lon_formatted}) is {lmt_str} on {lmt_date} January, UTC is:"
        options = time_gen_mcq_options(utc_hour, utc_min, utc_date, lmt_hour, lmt_min, lmt_date, lon_deg, is_east)
        
        # Create feedback map for 1-mark questions
        feedback_map = {
            "a": "Good job!",
            "b": "This option is incorrect, you most likely did not account for the change in date",
            "c": "This option is incorrect, you most likely added/subtracted Arc to Time incorrectly",
            "d": "This option is incorrect."
        }
        
        # Shuffle 1-mark options too
        shuffled_options, shuffled_feedback_map, new_correct_key = time_shuffle_options(options, feedback_map, "a")
        
        question_payload = {
            "tag": f"{marks} Mark -- Time",
            "question": question_text,
            "options": shuffled_options,
            "type": "mcq",
            "correct": new_correct_key,
            "meta": {
                "lmt_hour": lmt_hour,
                "lmt_min": lmt_min,
                "lmt_date": lmt_date,
                "utc_hour": utc_hour,
                "utc_min": utc_min,
                "utc_date": utc_date,
                "lon_deg": lon_deg,
                "is_east": is_east,
                "location": location,
                "lat": lat_formatted,
                "lon": lon_formatted,
                "feedback_map": shuffled_feedback_map
            }
        }
    else:
        question_text = f"If LMT at {location} ({lat_formatted} {lon_formatted}) is {lmt_str} on {lmt_date} January:"
        question_payload = {
            "tag": f"{marks} Mark -- Time",
            "question": question_text,
            "type": "typein",
            "meta": {
                "answer_hour": utc_hour,
                "answer_min": utc_min,
                "answer_date": utc_date,
                "tolerance": 5,
                "lon_deg": lon_deg,
                "is_east": is_east,
                "lmt_hour": lmt_hour,
                "lmt_min": lmt_min,
                "lmt_date": lmt_date
            }
        }
    
    # Return JSON for API requests, HTML for frontend
    if is_api_request:
        return JSONResponse(content=question_payload)
    else:
        return templates.TemplateResponse("time.html", {"request": request, "question": question_payload})

@time_router.post("/time/check-answer")
async def time_check_answer(
    question_type: str = Form(...),
    answer: Optional[str] = Form(None),
    correct: Optional[str] = Form(None),
    question_marks: int = Form(1),
    answer_time: Optional[str] = Form(None),
    answer_date: Optional[int] = Form(None),
    utc_hour: Optional[int] = Form(None),
    utc_min: Optional[int] = Form(None),
    utc_date: Optional[int] = Form(None),
    feedback_map: Optional[str] = Form(None)
):
    try:
        print(f"DEBUG: answer='{answer}', correct='{correct}', feedback_map='{feedback_map}'")
        
        if question_type == "mcq":
            if not answer or not correct:
                return JSONResponse(content={
                    "feedback": "Please select an answer", 
                    "color": "red", 
                    "solution_visible": False
                })
            
            is_correct = (answer == correct)
            color = "green" if is_correct else "red"
            
            # Handle feedback for both 1-mark and 2-mark questions using feedback_map
            if feedback_map:
                # Parse feedback_map from JSON string
                feedback_dict = json.loads(feedback_map)
                print(f"DEBUG: feedback_dict = {feedback_dict}")
                feedback = feedback_dict.get(answer, "This option is incorrect.")
            else:
                # Fallback (shouldn't happen if feedback_map is properly passed)
                feedback = "This option is incorrect."
            
        elif question_type == "typein":
            # Handle type-in questions (1-mark only)
            if not answer_time or answer_date is None:
                return JSONResponse(content={
                    "feedback": "Please enter both time and date", 
                    "color": "red", 
                    "solution_visible": False
                })
            
            try:
                if len(answer_time) != 4 or not answer_time.isdigit():
                    raise ValueError("Invalid time format")
                    
                user_hour = int(answer_time[:2])
                user_min = int(answer_time[2:])
                
                if user_hour > 23 or user_min > 59:
                    raise ValueError("Invalid time values")
                
                time_diff = abs((utc_hour * 60 + utc_min) - (user_hour * 60 + user_min))
                date_correct = (utc_date == answer_date)
                is_correct = time_diff <= 5 and date_correct
                
                color = "green" if is_correct else "red"
                feedback = "Good job!" if is_correct else "Incorrect, check your calculation and date roll."
                
            except (ValueError, TypeError):
                return JSONResponse(content={
                    "feedback": "Invalid input format. Enter time as HHMM (e.g., 2330) and date as number.", 
                    "color": "red", 
                    "solution_visible": False
                })
        else:
            return JSONResponse(content={
                "feedback": "Invalid question type", 
                "color": "red", 
                "solution_visible": False
            })
        
        return JSONResponse(content={
            "feedback": feedback, 
            "color": color, 
            "solution_visible": True
        })
        
    except Exception as e:
        print(f"Error in check_answer: {e}")
        return JSONResponse(content={
            "feedback": "Server error occurred. Please try again.", 
            "color": "red", 
            "solution_visible": False
        })

@time_router.post("/time/get-solution")
async def time_get_solution(
    solution: Optional[str] = Form(None),
    lon_deg: Optional[int] = Form(None),
    is_east: Optional[str] = Form(None),
    lmt_hour: Optional[int] = Form(None),
    lmt_min: Optional[int] = Form(None),
    utc_hour: Optional[int] = Form(None),
    utc_min: Optional[int] = Form(None),
    utc_date: Optional[int] = Form(None),
    lmt_date: Optional[int] = Form(None)
):
    try:
        # Check if this is a 2-mark question with pre-built solution
        if solution:
            return JSONResponse(content={"solution": solution})
        
        # For 1-mark questions, build solution dynamically
        if not all([lon_deg, is_east, lmt_hour is not None, lmt_min is not None, 
                   utc_hour is not None, utc_min is not None, utc_date is not None, lmt_date is not None]):
            return JSONResponse(content={"solution": "Missing required parameters for solution."})
        
        offset_hours, offset_mins = time_get_arc_to_time(lon_deg)
        direction = "East" if is_east.lower() == "true" else "West"
        ahead_behind = "ahead" if is_east.lower() == "true" else "behind"
        operation = "LMT - Longitude conversion" if is_east.lower() == "true" else "LMT + Longitude conversion"
        
        total_offset_mins = offset_hours * 60 + offset_mins
        
        solution_text = f"""1° of longitude = 4 mins
Therefore {lon_deg}°{direction[0]} = {total_offset_mins} mins = {offset_hours}h {offset_mins:02d}mins
{direction} means "{ahead_behind}" of UTC
Therefore UTC = {operation} (Arc to Time)



{lmt_hour:02d}{lmt_min:02d} {'- ' if is_east.lower() == 'true' else '+ '}{offset_hours}h {offset_mins:02d}mins
= {utc_hour:02d}{utc_min:02d}{' (previous day)' if utc_date < lmt_date else ' (same day)' if utc_date == lmt_date else ' (next day)'}



Therefore, Ans: {utc_hour:02d}{utc_min:02d} on {utc_date} January"""
        
        return JSONResponse(content={"solution": solution_text})
        
    except Exception as e:
        print(f"Error in get_solution: {e}")
        return JSONResponse(content={"solution": "Error generating solution."})
    
# Add this new endpoint that ONLY returns JSON
@time_router.post("/time/api/generate_question")
async def time_api_generate_question(data: GenerateQuestionRequest):
    """API-only endpoint that always returns JSON with solution included"""
    marks = data.marks
    
    airports = time_load_airport_data()
    
    if marks == 2:
        # Handle 2-mark questions
        template_choice = random.choices(["A","B"], weights=[3,2], k=1)[0]
        if template_choice == "A":
            q_text, options, feedback_map, solution_text, meta, correct_key = time_build_2mark_template_A(airports)
        else:
            q_text, options, feedback_map, solution_text, meta, correct_key = time_build_2mark_template_B()

        # Shuffle options ONCE here
        shuffled_options, shuffled_feedback_map, new_correct_key = time_shuffle_options(options, feedback_map, correct_key)

        meta["feedback_map"] = shuffled_feedback_map
        meta["solution"] = solution_text

        question_payload = {
            "tag": "2 Marks -- Time",
            "question": q_text,
            "options": shuffled_options,
            "type": "mcq",
            "correct": new_correct_key,
            "meta": meta,
            "solution": solution_text  # Add solution to response
        }

        return JSONResponse(content=question_payload)
    
    # Handle 1-mark questions
    airport_id = random.choice(list(airports.keys()))
    ap = airports[airport_id]
    lat_str, lon_str = ap["lat"], ap["lon"]
    
    lat_formatted, lon_formatted, lat_decimal, lon_decimal, lon_deg, is_east = time_parse_lat_lon(lat_str, lon_str)
    location = "X"
    
    lmt_hour = random.randint(0, 23)
    lmt_min = random.choice([0, 10, 20, 30, 40, 50])
    lmt_date = random.choice([5, 10, 15, 20, 25])
    
    utc_hour, utc_min, utc_date = time_lmt_to_utc(lmt_hour, lmt_min, lmt_date, lon_deg, is_east)
    
    if marks == 1:
        qtype = random.choice(["mcq", "typein"])
    else:
        qtype = "mcq"
    
    lmt_str = time_format_time(lmt_hour, lmt_min)
    
    # Generate solution for 1-mark questions
    offset_hours, offset_mins = time_get_arc_to_time(lon_deg)
    direction = "East" if is_east else "West"
    ahead_behind = "ahead" if is_east else "behind"
    operation = "LMT - Longitude conversion" if is_east else "LMT + Longitude conversion"
    
    total_offset_mins = offset_hours * 60 + offset_mins
    
    solution_text = f"""1° of longitude = 4 mins
Therefore {lon_deg}°{direction[0]} = {total_offset_mins} mins = {offset_hours}h {offset_mins:02d}mins
{direction} means "{ahead_behind}" of UTC
Therefore UTC = {operation} (Arc to Time)



{lmt_hour:02d}{lmt_min:02d} {'- ' if is_east else '+ '}{offset_hours}h {offset_mins:02d}mins
= {utc_hour:02d}{utc_min:02d}{' (previous day)' if utc_date < lmt_date else ' (same day)' if utc_date == lmt_date else ' (next day)'}



Therefore, Ans: {utc_hour:02d}{utc_min:02d} on {utc_date} January"""
    
    if qtype == "mcq":
        question_text = f"If LMT at {location} ({lat_formatted} {lon_formatted}) is {lmt_str} on {lmt_date} January, UTC is:"
        options = time_gen_mcq_options(utc_hour, utc_min, utc_date, lmt_hour, lmt_min, lmt_date, lon_deg, is_east)
        
        # Create feedback map for 1-mark questions
        feedback_map = {
            "a": "Good job!",
            "b": "This option is incorrect, you most likely did not account for the change in date",
            "c": "This option is incorrect, you most likely added/subtracted Arc to Time incorrectly",
            "d": "This option is incorrect."
        }
        
        # Shuffle 1-mark options too
        shuffled_options, shuffled_feedback_map, new_correct_key = time_shuffle_options(options, feedback_map, "a")
        
        question_payload = {
            "tag": f"{marks} Mark -- Time",
            "question": question_text,
            "options": shuffled_options,
            "type": "mcq",
            "correct": new_correct_key,
            "meta": {
                "lmt_hour": lmt_hour,
                "lmt_min": lmt_min,
                "lmt_date": lmt_date,
                "utc_hour": utc_hour,
                "utc_min": utc_min,
                "utc_date": utc_date,
                "lon_deg": lon_deg,
                "is_east": is_east,
                "location": location,
                "lat": lat_formatted,
                "lon": lon_formatted,
                "feedback_map": shuffled_feedback_map
            },
            "solution": solution_text  # Add solution to response
        }
    else:
        question_text = f"If LMT at {location} ({lat_formatted} {lon_formatted}) is {lmt_str} on {lmt_date} January:"
        question_payload = {
            "tag": f"{marks} Mark -- Time",
            "question": question_text,
            "type": "typein",
            "meta": {
                "answer_hour": utc_hour,
                "answer_min": utc_min,
                "answer_date": utc_date,
                "tolerance": 5,
                "lon_deg": lon_deg,
                "is_east": is_east,
                "lmt_hour": lmt_hour,
                "lmt_min": lmt_min,
                "lmt_date": lmt_date
            },
            "solution": solution_text  # Add solution to response
        }
    
    return JSONResponse(content=question_payload)
