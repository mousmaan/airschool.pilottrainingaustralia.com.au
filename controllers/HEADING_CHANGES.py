import random
from fastapi import APIRouter, Request, Query
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

head_router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Define the new question types and their marks
MARKS_TO_TYPES = {
    1: ['track_error', 'closing_angle', 'groundspeed'],
    2: ['actual_drift', 'eta_at_x'],
    3: ['track_to_intercept', 'new_heading_to_intercept', 'heading_change_required'] # Added new question type
}

def create_scenario():
    """Generates a random flight scenario adhering to the new rules."""
    distance_travelled = random.randrange(30, 90, 5)
    distance_remaining = random.randrange(30, 90, 5)
    distance_off_track = random.randint(2, 8)
    off_track_direction = random.choice(['L', 'R'])
    off_track_word = 'left' if off_track_direction == 'L' else 'right'
    gs = random.randint(120, 195) 
    duration_min = round((distance_travelled / gs) * 60)
    start_time_min = random.randint(0, 40)
    end_time_min = start_time_min + duration_min
    start_time = f"04{start_time_min:02d}"
    end_time = f"04{end_time_min:02d}"
    fpt = random.randint(45, 315)
    heading = (fpt + random.choice([-1, 1]) * random.randint(5, 15) + 360) % 360

    return {
        "distance_travelled": distance_travelled,
        "distance_remaining": distance_remaining,
        "distance_off_track": distance_off_track,
        "off_track_direction": off_track_direction,
        "off_track_word": off_track_word,
        "start_time": start_time,
        "end_time": end_time,
        'end_time_min': end_time_min,
        "duration_min": duration_min,
        "fpt": fpt,
        "heading": heading,
    }

def create_single_question(scenario, question_type):
    """Creates a single question with specific wrong answers and feedback."""
    q = {"scenario": scenario}

    # --- Core Calculations based on the scenario ---
    te = round((scenario["distance_off_track"] / scenario["distance_travelled"]) * 60)
    ca = round((scenario["distance_off_track"] / scenario["distance_remaining"]) * 60)
    total_dist = scenario["distance_travelled"] + scenario["distance_remaining"]
    te_on_total_dist = round((scenario["distance_off_track"] / total_dist) * 60)
    gs = round((scenario["distance_travelled"] / scenario["duration_min"]) * 60)

    if scenario['off_track_direction'] == 'R':
        tmg = (scenario['fpt'] + te + 360) % 360
    else:
        tmg = (scenario['fpt'] - te + 360) % 360
    
    drift = tmg - scenario['heading']
    if drift > 180: drift -= 360
    if drift < -180: drift += 360
    drift = round(drift)

    # --- Question Generation Logic ---

    if question_type == 'track_error':
        correct_ans = f"{te}°"
        wrong_ans_ca = f"{ca}°"
        wrong_ans_total = f"{te_on_total_dist}°"
        wrong_ans_rand = f"{abs(te + random.choice([-3, -2, 2, 3]))}°"
        options_with_feedback = [
            (correct_ans, "Good job!"),
            (wrong_ans_ca, "This option is incorrect. You most likely used the distance remaining (which calculates Closing Angle) rather than the distance travelled."),
            (wrong_ans_total, "This option is incorrect. You most likely used the total distance rather than the distance travelled."),
            (wrong_ans_rand, "This option is incorrect.")
        ]
        q.update({
            "marks": 1, 
            "type_name": 'Track Error',
            "question": f"If Heading and TAS have been constant between {scenario['start_time']} and {scenario['end_time']} with FPT of {scenario['fpt']}, what is the Track Error?"
        })

    elif question_type == 'closing_angle':
        correct_ans = f"{ca}°"
        wrong_ans_te = f"{te}°"
        wrong_ans_total = f"{te_on_total_dist}°"
        wrong_ans_rand = f"{abs(ca + random.choice([-3, -2, 2, 3]))}°"
        options_with_feedback = [
            (correct_ans, "Good job!"),
            (wrong_ans_te, "This option is incorrect. You most likely used the distance travelled (which calculates Track Error) rather than the distance remaining."),
            (wrong_ans_total, "This option is incorrect. You most likely used the total distance rather than the distance remaining."),
            (wrong_ans_rand, "This option is incorrect.")
        ]
        q.update({
            "marks": 1, 
            "type_name": 'Closing Angle',
            "question": f"If Heading and TAS have been constant between {scenario['start_time']} and {scenario['end_time']} with FPT of {scenario['fpt']}, what is the Closing Angle?"
        })

    elif question_type == 'heading_change_required': # NEW QUESTION TYPE
        total_correction = te - ca
        turn_direction = 'R' if scenario['off_track_direction'] == 'L' else 'L'
        
        correct_ans = f"{total_correction}°{turn_direction}"
        wrong_ans_te = f"{te}°{turn_direction}"
        wrong_ans_ca = f"{ca}°{turn_direction}"
        wrong_ans_dir = f"{total_correction}°{'L' if turn_direction == 'R' else 'R'}"
        
        options_with_feedback = [
            (correct_ans, "Good job!"),
            (wrong_ans_te, "This option is incorrect. This is only the Track Error. You also need to add the Closing Angle to intercept the destination."),
            (wrong_ans_ca, "This option is incorrect. This is only the Closing Angle. You also need to add the Track Error to account for the drift."),
            (wrong_ans_dir, "This option is incorrect. Check the direction of turn required to get back on track.")
        ]
        q.update({
            "marks": 3, 
            "type_name": 'Heading Change Required',
            "question": f"At {scenario['end_time']}, you are {scenario['distance_off_track']}nm {scenario['off_track_word']} of track after flying {scenario['distance_travelled']}nm. You have {scenario['distance_remaining']}nm to go. If heading and TAS have been held constant, what is the heading change required at this time to track direct to your destination?"
        })

    elif question_type == 'groundspeed':
        q.update({
            "type": 'input', 
            "type_name": 'Groundspeed', 
            "marks": 1,
            "question": f"If Heading and TAS have been constant between {scenario['start_time']} and {scenario['end_time']} with FPT of {scenario['fpt']}, determine the groundspeed.",
            "correct_answer": gs, 
            "tolerance": 2,
            "feedback_list": ["Good job!", "Your calculation is incorrect. Check the formula: Speed = Distance / Time."],
            "solution": f"Speed = distance / time (mins) x 60\n= {scenario['distance_travelled']}nm / {scenario['duration_min']}mins x 60\n= {gs} kts"
        })
        return q

    elif question_type == 'actual_drift':
        drift_val = abs(drift)
        drift_dir = 'R' if drift > 0 else 'L'
        correct_ans = f"{drift_val}°{drift_dir}"
        wrong_ans_dir = f"{drift_val}°{'L' if drift_dir == 'R' else 'R'}"
        wrong_tmg = (scenario['fpt'] - te + 360) % 360 if scenario['off_track_direction'] == 'R' else (scenario['fpt'] + te + 360) % 360
        wrong_drift_val = abs(round(wrong_tmg - scenario['heading']))
        wrong_ans_tmg = f"{wrong_drift_val}°{drift_dir}"
        wrong_ans_tmg_dir = f"{wrong_drift_val}°{'L' if drift_dir == 'R' else 'R'}"
        options_with_feedback = [
            (correct_ans, "Good job!"),
            (wrong_ans_dir, "This option is incorrect. You most likely got mixed up with the direction of drift."),
            (wrong_ans_tmg, "This option is incorrect. You most likely calculated the TMG incorrectly."),
            (wrong_ans_tmg_dir, "This option is incorrect.")
        ]
        q.update({
            "marks": 2, 
            "type_name": 'Actual Drift', 
            "question": f"If a Heading of {scenario['heading']} and TAS have been constant between {scenario['start_time']} and {scenario['end_time']} with FPT of {scenario['fpt']}, determine the actual drift."
        })

    elif question_type == 'track_to_intercept':
        correction = ca + te
        if scenario['off_track_direction'] == 'R':
            tti = (tmg - correction + 360) % 360
            wrong_ans_turn = (tmg + correction + 360) % 360
        else:
            tti = (tmg + correction + 360) % 360
            wrong_ans_turn = (tmg - correction + 360) % 360
        
        correct_ans = f"{tti:03d}°"
        wrong_tmg = (scenario['fpt'] - te + 360) % 360 if scenario['off_track_direction'] == 'R' else (scenario['fpt'] + te + 360) % 360
        wrong_tti = (wrong_tmg - correction + 360) % 360 if scenario['off_track_direction'] == 'R' else (wrong_tmg + correction + 360) % 360
        options_with_feedback = [
            (correct_ans, "Good job!"),
            (f"{wrong_ans_turn:03d}°", "This option is incorrect. You most likely applied the correction in the wrong direction (added instead of subtracting, or vice-versa)."),
            (f"{wrong_tti:03d}°", "This option is incorrect. You most likely calculated the initial Track Made Good (TMG) incorrectly."),
            (f"{((tti + random.randint(10, 20)) % 360):03d}°", "This option is incorrect.")
        ]
        q.update({
            "marks": 3, 
            "type_name": 'Track to Intercept',
            "question": f"If a Heading of {scenario['heading']} and TAS have been constant between {scenario['start_time']} and {scenario['end_time']} with FPT of {scenario['fpt']}, what is the Track to Intercept?"
        })

    elif question_type == 'new_heading_to_intercept':
        correction = ca + te
        if scenario['off_track_direction'] == 'R':
            new_hdg = (scenario['heading'] - correction + 360) % 360
            wrong_ans_turn = (scenario['heading'] + correction + 360) % 360
        else:
            new_hdg = (scenario['heading'] + correction + 360) % 360
            wrong_ans_turn = (scenario['heading'] - correction + 360) % 360

        correct_ans = f"{new_hdg:03d}°"
        options_with_feedback = [
            (correct_ans, "Good job!"),
            (f"{wrong_ans_turn:03d}°", "This option is incorrect. You most likely applied the heading correction in the wrong direction."),
            (f"{tmg:03d}°", "This option is incorrect. This is the Track Made Good, not the new heading required."),
            (f"{((new_hdg - random.randint(8, 15)) % 360):03d}°", "This option is incorrect.")
        ]
        q.update({
            "marks": 3, 
            "type_name": 'New Heading to Intercept', 
            "question": f"If a Heading of {scenario['heading']} and TAS have been constant between {scenario['start_time']} and {scenario['end_time']} with FPT of {scenario['fpt']}, determine the new Heading required at {scenario['end_time']} to intercept?"
        })

    elif question_type == 'eta_at_x':
        time_to_go_mins = (scenario['distance_remaining'] / gs) * 60
        eta_min = scenario['end_time_min'] + round(time_to_go_mins)
        eta_hour = int(eta_min / 60) + 4
        eta_min_rem = eta_min % 60
        eta_str = f"{eta_hour:02d}{eta_min_rem:02d}"
        q.update({
            "type": 'input', 
            "type_name": 'ETA at Destination', 
            "marks": 2,
            "question": f"If a Heading of {scenario['heading']} and TAS have been constant between {scenario['start_time']} and {scenario['end_time']} with FPT of {scenario['fpt']}, determine the ETA at X, provided the correct heading adjustments have been made.",
            "correct_answer": eta_str, 
            "tolerance": 2,
            "feedback_list": ["Good job!", "Your calculation is incorrect. First find the GS, then use it to find the time required for the remaining distance."],
            "solution": f"1. Find Groundspeed:\n   Speed = distance/time (mins) x 60\n   = {scenario['distance_travelled']}nm / {scenario['duration_min']}mins x 60 = {gs}kts\n\n2. Find Time to Destination:\n   Time = Distance / Speed\n   = {scenario['distance_remaining']}nm / {gs}kts x 60 = {time_to_go_mins:.1f} mins\n\n3. Calculate ETA:\n   ETA = Current Time + Time to Go\n   = {scenario['end_time']} + {round(time_to_go_mins)} mins = {eta_str}"
        })
        return q

    # --- Final processing for all MCQ questions ---
    te_sol = f"Track Error = distance off track x 60 / distance travelled\n= {scenario['distance_off_track']} x 60 / {scenario['distance_travelled']} = {te}°"
    ca_sol = f"Closing Angle = distance off track x 60 / distance remaining\n= {scenario['distance_off_track']} x 60 / {scenario['distance_remaining']} = {ca}°"
    tmg_sol = f"TMG = FPT +/- TE\n(We are {scenario['off_track_word']}, so we {'add' if scenario['off_track_direction'] == 'R' else 'subtract'} TE)\n= {scenario['fpt']}° {'+' if scenario['off_track_direction'] == 'R' else '-'} {te}° = {tmg:03d}°"

    if q['type_name'] == 'Track Error': q['solution'] = te_sol
    elif q['type_name'] == 'Closing Angle': q['solution'] = ca_sol
    elif q['type_name'] == 'Heading Change Required': q['solution'] = f"To find the total heading change, you must add the angle to stop drifting (Track Error) and the angle to get back to the destination (Closing Angle).\n\n1. {te_sol}\n2. {ca_sol}\n3. Total Change = TE - CA = {te}° - {ca}° = {te-ca}°"
    elif q['type_name'] == 'Actual Drift': q['solution'] = f"Drift = TMG - HDG\n1. {tmg_sol}\n2. Drift = {tmg:03d}° - {scenario['heading']:03d}° = {drift}° ({abs(drift)}° {'Right' if drift > 0 else 'Left'})"
    elif q['type_name'] == 'Track to Intercept':
        correction_dir = "LEFT (-)" if scenario['off_track_direction'] == 'R' else "RIGHT (+)"
        tti_val = (tmg - (te+ca) + 360) % 360 if scenario['off_track_direction'] == 'R' else (tmg + (te+ca) + 360) % 360
        q['solution'] = f"1. {te_sol}\n2. {ca_sol}\n3. {tmg_sol}\n4. Track to Intercept = TMG +/- (TE+CA)\n(To return to track, we must turn {correction_dir})\n= {tmg:03d}° {'-' if scenario['off_track_direction'] == 'R' else '+'} ({te}° + {ca}°) = {tti_val:03d}°"
    elif q['type_name'] == 'New Heading to Intercept':
        correction_dir = "LEFT (-)" if scenario['off_track_direction'] == 'R' else "RIGHT (+)"
        new_hdg_val = (scenario['heading'] - (te+ca) + 360) % 360 if scenario['off_track_direction'] == 'R' else (scenario['heading'] + (te+ca) + 360) % 360
        q['solution'] = f"1. Find total correction: TE + CA = {te}° + {ca}° = {te+ca}°\n2. Apply correction to current heading:\n(To return to track, we must turn {correction_dir})\nNew HDG = Current HDG {'-' if scenario['off_track_direction'] == 'R' else '+'} Correction\n= {scenario['heading']:03d}° {'-' if scenario['off_track_direction'] == 'R' else '+'} {te+ca}° = {new_hdg_val:03d}°"

    random.shuffle(options_with_feedback)
    final_options = [item[0] for item in options_with_feedback]
    final_feedback = [item[1] for item in options_with_feedback]
    q.update({
        "type": "mcq",
        "options": final_options,
        "correct_answer": final_options.index(correct_ans),
        "feedback_list": final_feedback
    })
    return q

def get_composite_question(marks):
    questions = []
    shared_scenario = create_scenario()
    if marks == 1:
        q_type = random.choice(MARKS_TO_TYPES[1])
        questions.append(create_single_question(shared_scenario, q_type))
    elif marks == 2:
        q_type = random.choice(MARKS_TO_TYPES[2])
        questions.append(create_single_question(shared_scenario, q_type))
    elif marks == 3:
        q_type = random.choice(MARKS_TO_TYPES[3])
        questions.append(create_single_question(shared_scenario, q_type))
    elif marks == 4:
        q_type_3 = random.choice(MARKS_TO_TYPES[3])
        q_type_1 = random.choice(MARKS_TO_TYPES[1])
        questions.append(create_single_question(shared_scenario, q_type_3))
        questions.append(create_single_question(shared_scenario, q_type_1))
    elif marks == 5:
        q_type_3 = random.choice(MARKS_TO_TYPES[3])
        q_type_2 = random.choice(MARKS_TO_TYPES[2])
        if random.choice([True, False]):
            questions.append(create_single_question(shared_scenario, q_type_3))
            questions.append(create_single_question(shared_scenario, q_type_2))
        else:
            questions.append(create_single_question(shared_scenario, q_type_2))
            questions.append(create_single_question(shared_scenario, q_type_3))
    return questions

@head_router.get("/api/question", response_class=JSONResponse)
async def get_question_by_marks(marks: int = Query(3, ge=1, le=5)):
    """
    API endpoint to fetch question(s) by marks (1–5).
    Example: /api/question?marks=3
    """
    question_list = get_composite_question(marks)
    return JSONResponse(content=question_list)


@head_router.get("/HEADING_CHANGES", response_class=HTMLResponse)
async def heading_changes_page(request: Request):
    """
    Renders the HEADING_CHANGES.html template
    """
    return templates.TemplateResponse("HEADING_CHANGES.html", {"request": request})