from fastapi import APIRouter, Request, Body
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional
import random
import math

# FastAPI router setup
conversion_router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Pydantic models for request validation
class QuestionRequest(BaseModel):
    question_type: Optional[str] = '1'
    question_mode: Optional[str] = 'random'

class AnswerCheckRequest(BaseModel):
    answer: str
    correct_answer: Optional[float] = None
    solution: Optional[str] = None

# Conversion factors (distance/weight/volume)
CONVERSIONS_MODULE_FACTORS = {
    'nm_to_sm': 1.151,
    'nm_to_km': 1.852,
    'km_to_sm': 0.621,
    'nm_to_ft': 6076,
    'km_to_ft': 3281,
    'ft_to_inches': 12,
    'ft_to_cm': 30.48,
    'cm_to_inches': 0.394,
    'm_to_ft': 3.281,
    'lbs_to_kg': 0.4536,
    'kg_to_lbs': 2.2046,
    'usg_to_imp': 0.833,
    'imp_to_usg': 1.200,
    'usg_to_l': 3.79,
    'l_to_usg': 0.264,
    'imp_to_l': 4.546,
    'l_to_imp': 0.220,
}

CONVERSIONS_MODULE_FUEL_WEIGHTS = {
    'avtur': {'usg': 6.7, 'imp': 8.0, 'litres': 1.76},
    'avgas': {'usg': 6.0, 'imp': 7.2, 'litres': 1.58}
}

def conversions_generate_1_mark_question():
    templates = [
        {'from': 'Nautical Miles', 'to': 'Statute Miles', 'factor': 'nm_to_sm', 'range': (1, 100), 'unit_from': 'NM', 'unit_to': 'SM'},
        {'from': 'Nautical Miles', 'to': 'Kilometres', 'factor': 'nm_to_km', 'range': (1, 100), 'unit_from': 'NM', 'unit_to': 'KM'},
        {'from': 'Kilometres', 'to': 'Statute Miles', 'factor': 'km_to_sm', 'range': (1, 100), 'unit_from': 'KM', 'unit_to': 'SM'},
        {'from': 'Feet', 'to': 'Inches', 'factor': 'ft_to_inches', 'range': (1, 50), 'unit_from': 'ft', 'unit_to': 'inches'},
        {'from': 'Feet', 'to': 'Centimetres', 'factor': 'ft_to_cm', 'range': (1, 50), 'unit_from': 'ft', 'unit_to': 'cm'},
        {'from': 'Centimetres', 'to': 'Inches', 'factor': 'cm_to_inches', 'range': (1, 100), 'unit_from': 'cm', 'unit_to': 'inches'},
        {'from': 'Statute Miles', 'to': 'Nautical Miles', 'factor': 'sm_to_nm', 'range': (1, 100), 'unit_from': 'SM', 'unit_to': 'NM'},
        {'from': 'Kilometres', 'to': 'Nautical Miles', 'factor': 'km_to_nm', 'range': (1, 100), 'unit_from': 'KM', 'unit_to': 'NM'},
        {'from': 'Statute Miles', 'to': 'Kilometres', 'factor': 'sm_to_km', 'range': (1, 100), 'unit_from': 'SM', 'unit_to': 'KM'},
        {'from': 'Pounds', 'to': 'Kilograms', 'factor': 'lbs_to_kg', 'range': (1, 100), 'unit_from': 'lbs', 'unit_to': 'kg'},
        {'from': 'Kilograms', 'to': 'Pounds', 'factor': 'kg_to_lbs', 'range': (1, 100), 'unit_from': 'kg', 'unit_to': 'lbs'},
        {'from': 'US Gallons', 'to': 'Imperial Gallons', 'factor': 'usg_to_imp', 'range': (1, 100), 'unit_from': 'USG', 'unit_to': 'IMP'},
        {'from': 'Imperial Gallons', 'to': 'US Gallons', 'factor': 'imp_to_usg', 'range': (1, 100), 'unit_from': 'IMP', 'unit_to': 'USG'},
        {'from': 'US Gallons', 'to': 'Litres', 'factor': 'usg_to_l', 'range': (1, 100), 'unit_from': 'USG', 'unit_to': 'L'},
        {'from': 'Litres', 'to': 'US Gallons', 'factor': 'l_to_usg', 'range': (1, 100), 'unit_from': 'L', 'unit_to': 'USG'},
        {'from': 'Imperial Gallons', 'to': 'Litres', 'factor': 'imp_to_l', 'range': (1, 100), 'unit_from': 'IMP', 'unit_to': 'L'},
        {'from': 'Litres', 'to': 'Imperial Gallons', 'factor': 'l_to_imp', 'range': (1, 100), 'unit_from': 'L', 'unit_to': 'IMP'},
    ]
    template = random.choice(templates)
    value = random.randint(*template['range'])
    if template['factor'] in CONVERSIONS_MODULE_FACTORS:
        factor = CONVERSIONS_MODULE_FACTORS[template['factor']]
    else:
        reverse_factors = {
            'sm_to_nm': 1/CONVERSIONS_MODULE_FACTORS['nm_to_sm'],
            'km_to_nm': 1/CONVERSIONS_MODULE_FACTORS['nm_to_km'],
            'sm_to_km': 1/CONVERSIONS_MODULE_FACTORS['km_to_sm'],
        }
        factor = reverse_factors.get(template['factor'], 1)
    correct_answer = round(value * factor)
    question = f"Convert {value} {template['from']} into {template['to']}? (Round your final answer to the nearest whole number.)"
    solution = (
        f"Refer AIP GEN 2.6-2\n"
        f"1 {template['unit_from']} = {factor} {template['unit_to']}\n"
        f"Therefore {value} {template['unit_from']} = {correct_answer} {template['unit_to']}\n"
        "The final answer is rounded to the nearest whole number."
    )
    return {
        'question': question,
        'correct_answer': correct_answer,
        'solution': solution,
        'question_id': 1,
        'marks': 1,
        'type': 'distance'
    }

def conversions_generate_2_mark_question():
    templates = [
        {'fuel': 'AVTUR', 'from_unit': 'Imperial Gallons', 'to_unit': 'pounds', 'from_key': 'imp', 'to_key': 'lbs'},
        {'fuel': 'AVGAS', 'from_unit': 'Imperial Gallons', 'to_unit': 'pounds', 'from_key': 'imp', 'to_key': 'lbs'},
        {'fuel': 'AVTUR', 'from_unit': 'US Gallons', 'to_unit': 'pounds', 'from_key': 'usg', 'to_key': 'lbs'},
        {'fuel': 'AVGAS', 'from_unit': 'US Gallons', 'to_unit': 'pounds', 'from_key': 'usg', 'to_key': 'lbs'},
        {'fuel': 'AVTUR', 'from_unit': 'Litres', 'to_unit': 'pounds', 'from_key': 'litres', 'to_key': 'lbs'},
        {'fuel': 'AVGAS', 'from_unit': 'Litres', 'to_unit': 'pounds', 'from_key': 'litres', 'to_key': 'lbs'},
        {'fuel': 'AVTUR', 'from_unit': 'Imperial Gallons', 'to_unit': 'kilograms', 'from_key': 'imp', 'to_key': 'kg'},
        {'fuel': 'AVGAS', 'from_unit': 'Imperial Gallons', 'to_unit': 'kilograms', 'from_key': 'imp', 'to_key': 'kg'},
    ]
    template = random.choice(templates)
    value = random.randint(10, 100)
    fuel_type = template['fuel'].lower()
    from_key = template['from_key']
    if from_key == 'imp':
        weight_per_unit = CONVERSIONS_MODULE_FUEL_WEIGHTS[fuel_type]['imp']
    elif from_key == 'usg':
        weight_per_unit = CONVERSIONS_MODULE_FUEL_WEIGHTS[fuel_type]['usg']
    else:
        weight_per_unit = CONVERSIONS_MODULE_FUEL_WEIGHTS[fuel_type]['litres']
    intermediate_result = value * weight_per_unit
    if template['to_key'] == 'kg':
        final_result = round(intermediate_result * CONVERSIONS_MODULE_FACTORS['lbs_to_kg'])
        final_unit = 'kilograms'
    else:
        final_result = round(intermediate_result)
        final_unit = 'pounds'
    question = f"How many {template['to_unit']} is {value} {template['from_unit']} of {template['fuel']}? (Round your final answer to the nearest whole number.)"
    solution = (
        f"Refer AIP GEN 2.6-1\n"
        f"1 {template['from_unit']} of {template['fuel']} = {weight_per_unit} lbs\n"
        f"{value} {template['from_unit']} = {intermediate_result} lbs\n"
        f"{intermediate_result} lbs = {final_result} {final_unit}\n"
        "The final answer is rounded to the nearest whole number."
    )
    return {
        'question': question,
        'correct_answer': final_result,
        'solution': solution,
        'question_id': 2,
        'marks': 2,
        'type': 'distance'
    }

def conversions_generate_direction_question():
    tt = random.randint(0, 359)
    variation_value = random.randint(1, 13)
    deviation_value = random.randint(0, 20)
    variation_sign = random.choice(['E', 'W'])
    deviation_sign = random.choice(['E', 'W'])

    if variation_sign == 'E':
        mh = tt - variation_value
        var_operation = 'subtract'
        var_sign = '-'
    else:
        mh = tt + variation_value
        var_operation = 'add'
        var_sign = '+'

    mh = round(mh) % 360

    solution = (
        f"True Track (TT) = {tt:03d}°\n\n"
        f"Apply Variation ({variation_sign} is least/best):\n"
        f"{variation_value}°{variation_sign} → {var_operation} {variation_value}°\n"
        f"Magnetic Heading (MH) = {tt:03d}° {var_sign} {variation_value}° = {mh:03d}°\n"
        "The final answer is rounded to the nearest whole number."
    )
    question = (
        f"Given true track is {tt:03d}°, {variation_value}°{variation_sign} Variation, and {deviation_value}°{deviation_sign} Deviation, "
        f"determine the Magnetic Heading. (Round your final answer to the nearest whole number.)"
    )

    return {
        'question': question,
        'correct_answer': mh,
        'solution': solution,
        'question_id': 3,
        'marks': 1,
        'type': 'direction'
    }

def conversions_generate_question(question_type):
    if question_type == '1':
        return conversions_generate_1_mark_question()
    else:
        return conversions_generate_2_mark_question()

def conversions_check_answer(user_answer, correct_answer):
    try:
        user_answer = int(round(float(user_answer)))
        correct_answer = int(round(correct_answer))
        is_correct = abs(user_answer - correct_answer) <= 2
        return is_correct
    except ValueError:
        return None

# ---------------------- FASTAPI ROUTES ----------------------

@conversion_router.get('/conversions', response_class=HTMLResponse)
@conversion_router.get('/conversions/', response_class=HTMLResponse)
async def conversions_index(request: Request):
    return templates.TemplateResponse('conversions.html', {'request': request})

@conversion_router.post('/conversions/generate_question')
async def conversions_generate_question_route(data: QuestionRequest):
    data_dict = data.dict()
    question_type = data_dict.get('question_type', '1')
    question_mode = data_dict.get('question_mode', 'random')

    if question_mode == 'direction':
        question_data = conversions_generate_direction_question()
    elif question_mode == 'distance':
        question_data = conversions_generate_question(question_type)
    else:
        if random.choice(['distance', 'direction']) == 'direction':
            question_data = conversions_generate_direction_question()
        else:
            question_data = conversions_generate_question(question_type)

    return JSONResponse(content=question_data)

@conversion_router.post('/conversions/check_answer')
async def conversions_check_answer_route(data: AnswerCheckRequest):
    data_dict = data.dict()
    user_answer = data_dict.get('answer', '')
    correct_answer = data_dict.get('correct_answer', None)
    solution = data_dict.get('solution', None)
    
    if correct_answer is None or solution is None:
        return JSONResponse(content={'error': 'Missing answer data'})
    
    is_correct = conversions_check_answer(user_answer, correct_answer)
    
    if is_correct is None:
        return JSONResponse(content={
            'is_correct': False, 
            'correct_answer': correct_answer, 
            'solution': solution, 
            'user_answer': user_answer, 
            'error': 'Please enter a valid number'
        })
    
    return JSONResponse(content={
        'is_correct': is_correct, 
        'correct_answer': correct_answer, 
        'solution': solution, 
        'user_answer': user_answer
    })
