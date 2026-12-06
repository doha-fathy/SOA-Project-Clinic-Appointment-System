import mysql.connector

from flask import Flask, jsonify, request
from database import get_connection
from config import SERVICE_PORT
from datetime import datetime, time, timedelta

app = Flask(__name__)


# ------------ Standard Error Format ------------
def error_response(status, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status

@app.errorhandler(404)
def handle_not_found(e):
    return error_response(404, "NOT_FOUND", "The requested resource or endpoint was not found")


@app.errorhandler(405)
def handle_method_not_allowed(e):
    return error_response(405, "METHOD_NOT_ALLOWED", "HTTP method not allowed for this endpoint")

@app.errorhandler(500)
def handle_internal_server_error(e):
    return error_response( 500,"INTERNAL_SERVER_ERROR","An unexpected internal server error occurred")

def parse_positive_int(raw_id):
    """Validate that a path ID is a positive integer (> 0)."""
    if not raw_id.isdigit() or int(raw_id) <= 0:
        return None
    return int(raw_id)

def format_doctor_to_json(doctor):
    return {
        "doctor_id": doctor["doctor_id"],
        "name": doctor["name"],
        "specialty": doctor["specialty"],
        "consultation_fee": float(doctor["consultation_fee"]),
        "room": doctor["room"]
    }


def format_slot(slot):
    start_time = slot["start_time"]

    if isinstance(start_time, timedelta):
        start_time = (datetime.min + start_time).strftime("%H:%M")
    elif isinstance(start_time, time):
        start_time = start_time.strftime("%H:%M")

    return {
        "slot_id": slot["slot_id"],
        "doctor_id": slot["doctor_id"],
        "slot_date": slot["slot_date"].isoformat(),
        "start_time": start_time,
        "status": slot["status"]
    }


def close_database(cursor, connection):
    """Close database resources safely, including after an error."""
    if cursor is not None:
        cursor.close()

    if connection is not None:
        connection.close()


# ------------ 1. GET All Doctors ------------
@app.route("/api/doctors", methods=["GET"])
def get_doctors():
    connection = None
    cursor = None

    specialty = request.args.get("specialty", "")

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        if specialty:
            cursor.execute("SELECT * FROM doctors WHERE specialty = %s", (specialty,) )
        else:
            cursor.execute("SELECT * FROM doctors")

        doctors = cursor.fetchall()
        result = [format_doctor_to_json(doctor) for doctor in doctors]

        return jsonify(result), 200

    except mysql.connector.Error:
        return error_response( 503,"SERVICE_UNAVAILABLE", "Database connection failed")

    finally:
        close_database(cursor, connection)


# ------------ 2. GET One Doctor ------------
@app.route("/api/doctors/<doctor_id>", methods=["GET"])
def get_doctor(doctor_id):
    
    doc_id = parse_positive_int(doctor_id)
    if doc_id is None:
        return error_response(400, "VALIDATION_ERROR", "doctor_id must be a positive integer")
    
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute( "SELECT * FROM doctors WHERE doctor_id = %s",(doc_id,))
        doctor = cursor.fetchone()

        if doctor is None:
            return error_response(404, "NOT_FOUND", "Doctor not found")

        result = format_doctor_to_json(doctor)
        return jsonify(result), 200

    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database connection failed")

    finally:
        close_database(cursor, connection)


# ------------ 3. GET Available Doctor Slots ------------
@app.route("/api/doctors/<doctor_id>/slots", methods=["GET"])
def get_doctor_slots(doctor_id):
    doc_id = parse_positive_int(doctor_id)
    if doc_id is None:
        return error_response(400, "VALIDATION_ERROR", "doctor_id must be a positive integer")
    
    connection = None
    cursor = None

    slot_date = request.args.get("date")

    # Validate the optional date parameter
    if slot_date:
        try:
            parsed_date = datetime.strptime(slot_date, "%Y-%m-%d")

            # Reject dates that do not exactly match YYYY-MM-DD
            if parsed_date.strftime("%Y-%m-%d") != slot_date:
                raise ValueError

        except ValueError:
            return error_response(400, "VALIDATION_ERROR", "Date must be in YYYY-MM-DD format")

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Check if doctor exists
        cursor.execute("SELECT doctor_id FROM doctors WHERE doctor_id = %s", (doc_id,))
        doctor = cursor.fetchone()

        if doctor is None:
            return error_response(404, "NOT_FOUND", "Doctor not found")

        # Get available slots only
        if slot_date:
            cursor.execute("""SELECT * FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE' AND slot_date = %s
                   ORDER BY slot_date, start_time""",(doc_id, slot_date)
                   )
        else:
            cursor.execute("""SELECT * FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE' 
                           ORDER BY slot_date, start_time""",(doc_id,))

        slots = cursor.fetchall()
        result = [format_slot(slot) for slot in slots]

        return jsonify(result), 200

    except mysql.connector.Error:
        return error_response( 503, "SERVICE_UNAVAILABLE","Database connection failed")

    finally:
        close_database(cursor, connection)


# ------------ 4. GET One Slot ------------
@app.route("/api/slots/<slot_id>", methods=["GET"])
def get_slot(slot_id):
    s_id = parse_positive_int(slot_id)
    if s_id is None:
        return error_response(400, "VALIDATION_ERROR", "slot_id must be a positive integer")
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT * FROM slots WHERE slot_id = %s",(s_id,))
        slot = cursor.fetchone()

        if slot is None:
            return error_response(404, "NOT_FOUND", "Slot not found")

        return jsonify(format_slot(slot)), 200

    except mysql.connector.Error:
        return error_response( 503,"SERVICE_UNAVAILABLE","Database connection failed")

    finally:
        close_database(cursor, connection)


# ------------ 5. Reserve Slot ------------
@app.route("/api/slots/<slot_id>/reserve", methods=["PUT"])
def reserve_slot(slot_id):
    s_id = parse_positive_int(slot_id)
    if s_id is None:
        return error_response(400, "VALIDATION_ERROR", "slot_id must be a positive integer")
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Atomic update to avoid double booking
        cursor.execute("UPDATE slots SET status = 'BOOKED' WHERE slot_id = %s AND status = 'AVAILABLE'", (s_id,) )

        if cursor.rowcount == 0:
            cursor.execute("SELECT status FROM slots WHERE slot_id = %s",(s_id,) )
            slot = cursor.fetchone()
            connection.rollback()

            if slot is None:
                return error_response(404, "NOT_FOUND", "Slot not found")

            return error_response(409, "SLOT_NOT_AVAILABLE", f"Slot {s_id} is already booked")

        connection.commit()

        return jsonify({
            "message": "Slot reserved successfully",
            "slot_id": s_id,
            "status": "BOOKED"
        }), 200

    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()

        return error_response(  503, "SERVICE_UNAVAILABLE", "Database operation failed")

    finally:
        close_database(cursor, connection)


# ------------ 6. Release Slot ------------
@app.route("/api/slots/<slot_id>/release", methods=["PUT"])
def release_slot(slot_id):
    s_id = parse_positive_int(slot_id)
    if s_id is None:
        return error_response(400, "VALIDATION_ERROR", "slot_id must be a positive integer")
    
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """UPDATE slots
               SET status = 'AVAILABLE'
               WHERE slot_id = %s AND status = 'BOOKED'""",
            (s_id,)
        )

        if cursor.rowcount == 0:
            cursor.execute("SELECT status FROM slots WHERE slot_id = %s",(s_id,))
            slot = cursor.fetchone()
            connection.rollback()

            if slot is None:
                return error_response(404, "NOT_FOUND", "Slot not found")

            return error_response( 409, "INVALID_STATUS", "Slot is not currently booked")

        connection.commit()

        return jsonify({
            "message": "Slot released successfully",
            "slot_id": s_id,
            "status": "AVAILABLE"
        }), 200

    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()

        return error_response( 503, "SERVICE_UNAVAILABLE","Database operation failed" )

    finally:
        close_database(cursor, connection)


# ------------ Health Check ------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "doctor",
        "status": "UP"
    }), 200
    
if __name__ == "__main__":
    app.run( host="0.0.0.0",port=SERVICE_PORT,debug=False )