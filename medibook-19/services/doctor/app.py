
import mysql.connector

from flask import Flask, jsonify, request
from database import get_connection
from config import SERVICE_PORT
from datetime import datetime, time, timedelta

app = Flask(__name__)


# ------------ Standard Error Format ------------
def error_response(status,code, message):
    return jsonify({
        "error": { "code": code,"message": message }
    }), status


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


# ------------ 1. GET All Doctors ------------
@app.route("/api/doctors", methods =["GET"])
def get_doctors():

    specialty = request.args.get("specialty" , '')

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        if specialty:
            cursor.execute(  "SELECT * FROM doctors WHERE specialty = %s", (specialty,) )
        else:
            cursor.execute("SELECT * FROM doctors")

        doctors = cursor.fetchall()

        result = [format_doctor_to_json(d) for d in doctors]

        cursor.close()
        connection.close()

        return jsonify(result),200

    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE","Database connection failed")



# ------------  2. GET One Doctor ------------ 
@app.route("/api/doctors/<int:doctor_id>", methods =["GET"])
def get_doctor(doctor_id):

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)


        cursor.execute(  "SELECT * FROM doctors WHERE  doctor_id  = %s", (doctor_id,) )
        
        doctor = cursor.fetchone()
        cursor.close()
        connection.close()

        if doctor:
            result = format_doctor_to_json(doctor)
            return jsonify(result), 200

        else:
            return error_response(404,"NOT_FOUND", "Doctor not found")
                

    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE","Database connection failed")


# ------------  3. GET Available Doctor Slots ------------ 

@app.route("/api/doctors/<int:doctor_id>/slots", methods=["GET"])
def get_doctor_slots(doctor_id):

    slot_date = request.args.get("date")

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if doctor exists
        cursor.execute("SELECT doctor_id FROM doctors WHERE doctor_id = %s", (doctor_id,))

        doctor = cursor.fetchone()

        if doctor is None:
            cursor.close()
            conn.close()
            return error_response( 404, "NOT_FOUND", "Doctor not found" )

        # Get available slots only
        if slot_date:
            cursor.execute("SELECT * FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE' AND slot_date = %s ORDER BY slot_date, start_time",
                (doctor_id, slot_date))
        else:
            cursor.execute( "SELECT * FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE' ORDER BY slot_date, start_time",
                (doctor_id,)  )    

        slots = cursor.fetchall()

        result = [format_slot(s) for s in slots]

        cursor.close()
        conn.close()

        return jsonify(result), 200

    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE",  "Database connection failed")


# ------------  4. GET One Slot ------------ 
@app.route("/api/slots/<int:slot_id>", methods=["GET"])
def get_slot(slot_id):

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM slots WHERE slot_id = %s", (slot_id,) )
        slot = cursor.fetchone()

        cursor.close()
        conn.close()

        if slot is None:
            return error_response(  404, "NOT_FOUND", "Slot not found" )

        return jsonify(format_slot(slot)), 200

    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE","Database connection failed")


# ------------  5. Reserve Slot ------------ 
@app.route("/api/slots/<int:slot_id>/reserve", methods=["PUT"])
def reserve_slot(slot_id):

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        # Atomic update to avoid double booking
        cursor.execute("UPDATE slots SET status = 'BOOKED' WHERE slot_id = %s AND status = 'AVAILABLE'", (slot_id,))
        if cursor.rowcount == 0:

            cursor.execute( "SELECT status FROM slots WHERE slot_id = %s", (slot_id,))

            slot = cursor.fetchone()

            conn.rollback()
            cursor.close()
            conn.close()

            if slot is None:
                return error_response(404, "NOT_FOUND", "Slot not found" )

            return error_response( 409,"SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked")

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            "message": "Slot reserved successfully",
            "slot_id": slot_id,
            "status": "BOOKED"
        }), 200

    except mysql.connector.Error:
        if conn and conn.is_connected():
            conn.rollback()
            conn.close()

        return error_response(503, "SERVICE_UNAVAILABLE",   "Database operation failed")



# ------------  6. Release Slot ------------ 
@app.route("/api/slots/<int:slot_id>/release", methods=["PUT"])
def release_slot(slot_id):

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("UPDATE slots SET status = 'AVAILABLE' WHERE slot_id = %s AND status = 'BOOKED'", (slot_id,))

        if cursor.rowcount == 0:

            cursor.execute( "SELECT status FROM slots WHERE slot_id = %s", (slot_id,))

            slot = cursor.fetchone()

            connection.rollback()
            cursor.close()
            connection.close()

            if slot is None:
                return error_response( 404, "NOT_FOUND", "Slot not found")

            return error_response( 409,  "INVALID_STATUS","Slot is not currently booked"  )

        connection.commit()

        cursor.close()
        connection.close()

        return jsonify({
            "message": "Slot released successfully",
            "slot_id": slot_id,
            "status": "AVAILABLE"
        }), 200

    except mysql.connector.Error:
        if connection and connection.is_connected():
            connection.rollback()
            connection.close()

        return error_response(503, "SERVICE_UNAVAILABLE","Database operation failed")


# ------------ Health Check ------------ 
@app.route("/health", methods=["GET"])
def health():

    return jsonify({
        "service": "Doctor & Schedule Service",
        "status": "UP"
    }), 200


if __name__ == "__main__":
    app.run( host="0.0.0.0", port=SERVICE_PORT,debug=True)
