from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from utils.geo_utils import calculate_geodesic
from utils.airport_utils import find_airport_by_name
from utils.data_loader import airports
import logging

# Configure logger (logging setup is in app.py)
logger = logging.getLogger(__name__)

map_bp = Blueprint('map', __name__)

@map_bp.route('/get_map_data', methods=['POST'])

def get_map_data_endpoint():
    """
    Endpoint to get map data for an existing question.
    Expected JSON payload:
    {
        "question_details": {
            "departure_name": str,
            "arrival_name": str,
            "land1_name": str,
            "land2_name": str,
            "tas" or "tas_single_engine": float,
            "wind" or "wind_single_engine": {"direction": float, "speed": float}
        },
        "reference": "L1"  // Chart reference (L1-L8)
    }
    """
    try:
        logger.info("📥 Received request for /get_map_data")

        data = request.get_json(force=True) or {}
        logger.debug(f"Raw request data: {data}")

        if not data or 'question_details' not in data or 'reference' not in data:
            logger.error("Missing required parameters: question_details and reference")
            return jsonify({'error': 'Missing required parameters: question_details and reference'}), 400

        details = data['question_details']
        reference = data['reference']
        logger.info(f"Reference provided: {reference}")
        logger.debug(f"Question details: {details}")

        # Validate reference
        if not reference.startswith('L') or not reference[1:].isdigit() or int(reference[1:]) < 1 or int(reference[1:]) > 8:
            logger.error(f"Invalid reference format: {reference}")
            return jsonify({'error': 'Invalid reference format. Must be L1 through L8'}), 400

        # Extract and validate airport information
        required_keys = ['departure_name', 'arrival_name', 'land1_name', 'land2_name']
        if not all(key in details for key in required_keys):
            missing = list(set(required_keys) - set(details.keys()))
            logger.error(f"Missing required question_details keys: {missing}")
            return jsonify({'error': f'Missing required question_details keys: {missing}'}), 400

        dep_name = details['departure_name']
        arr_name = details['arrival_name']
        land1_name = details['land1_name']
        land2_name = details['land2_name']

        # Handle TAS and Wind (accepts both default and single_engine formats)
        tas = details.get('tas') or details.get('tas_single_engine')
        wind_data = details.get('wind') or details.get('wind_single_engine')

        if tas is None or wind_data is None:
            logger.error("Missing TAS or Wind data in request")
            return jsonify({'error': 'Missing TAS or Wind data'}), 400

        wind_speed = wind_data.get('speed')
        wind_dir = wind_data.get('direction')

        if wind_speed is None or wind_dir is None:
            logger.error("Incomplete wind data: speed or direction missing")
            return jsonify({'error': 'Incomplete wind data: speed or direction missing'}), 400

        logger.info(f"Inputs extracted → Departure: {dep_name}, Arrival: {arr_name}, "
                    f"Land1: {land1_name}, Land2: {land2_name}, "
                    f"TAS: {tas} (key used: {'tas' if 'tas' in details else 'tas_single_engine'}), "
                    f"Wind: {wind_dir}/{wind_speed} "
                    f"(key used: {'wind' if 'wind' in details else 'wind_single_engine'})")

        # Find airports on the chart
        dep1 = find_airport_by_name(dep_name, reference, airports)
        arr1 = find_airport_by_name(arr_name, reference, airports)
        land1_map = find_airport_by_name(land1_name, reference, airports)
        land2_map = find_airport_by_name(land2_name, reference, airports)

        logger.debug(f"Airport lookup results: dep1={dep1}, arr1={arr1}, land1={land1_map}, land2={land2_map}")

        if not all([dep1, arr1, land1_map, land2_map]):
            logger.error("Could not find all airports on the specified chart")
            return jsonify({'error': 'Could not find all airports on the specified chart'}), 400

        # Calculate geodesic for map
        P5 = (dep1.lat, dep1.long)
        P6 = (arr1.lat, arr1.long)
        P7 = (land1_map.lat, land1_map.long)
        P8 = (land2_map.lat, land2_map.long)

        logger.info(f"Geodesic calculation input → P5={P5}, P6={P6}, P7={P7}, P8={P8}, "
                    f"TAS={tas}, WindDir={wind_dir}, WindSpeed={wind_speed}")

        geodesic_results_1 = calculate_geodesic(P5, P6, P7, P8, tas, wind_speed, wind_dir, chart_id=reference)

        if not geodesic_results_1:
            logger.error("Geodesic calculation failed")
            return jsonify({'error': 'Geodesic calculation failed'}), 500

        logger.info("✅ Geodesic calculation successful")
        

        response = {
            'geodesic_1': geodesic_results_1,
            'map_data': {
                'chart_reference': reference,
                'airports': {
                    'departure': {'code': dep1.code, 'name': dep1.name, 'lat': dep1.lat, 'long': dep1.long},
                    'arrival': {'code': arr1.code, 'name': arr1.name, 'lat': arr1.lat, 'long': arr1.long},
                    'land1': {'code': land1_map.code, 'name': land1_map.name, 'lat': land1_map.lat, 'long': land1_map.long},
                    'land2': {'code': land2_map.code, 'name': land2_map.name, 'lat': land2_map.lat, 'long': land2_map.long}
                }
            }
        }

        logger.info("📤 Sending response for /get_map_data")
        

        return jsonify(response), 200

    except KeyError as e:
        logger.error(f"KeyError: {str(e)}")
        return jsonify({'error': f'Missing key in request data: {str(e)}'}), 400
    except ValueError as ve:
        logger.error(f"ValueError: {str(ve)}")
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500
