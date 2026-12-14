from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import mysql.connector
import requests

from config import SERVICE_PORT, SERVICE_URLS, CALL_TIMEOUT
from database import get_connection
from datetime import datetime

app = Flask(__name__)


# ------------ Standard Error Format ------------
def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status

class ServiceUnavailableError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message

@app.errorhandler(ServiceUnavailableError)
def handle_service_unavailable_error(e):
    return error_response(503, "SERVICE_UNAVAILABLE", f"{e.message} service is unavailable")

@app.errorhandler(404)
def handle_not_found(error):
    return error_response(
        404,
        "NOT_FOUND",
        "The requested endpoint was not found"
    )


@app.errorhandler(405)
def handle_method_not_allowed(error):
    return error_response(
        405,
        "METHOD_NOT_ALLOWED",
        "The HTTP method is not allowed for this endpoint"
    )


@app.errorhandler(500)
def handle_internal_server_error(error):
    return error_response(
        500,
        "INTERNAL_SERVER_ERROR",
        "An unexpected internal server error occurred"
    )


@app.errorhandler(HTTPException)
def handle_http_error(e):
    if e.code and e.code < 500:
        return error_response(e.code, "VALIDATION_ERROR", e.description)
    return error_response(e.code or 500, "INTERNAL_ERROR", "An unexpected server error occurred")


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception("Unexpected error")
    return error_response(503, "SERVICE_UNAVAILABLE", "Database unavailable")

@app.errorhandler(mysql.connector.Error)
def handle_database_error(e):
    app.logger.exception("Database error")
    return error_response(503, "SERVICE_UNAVAILABLE", "Database unavailable")

#======================= Phase 2 =====================================

# db helper functions
def fetch_all(sql,params=()):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        conn.close()

def fetch_one(sql,params=()):
    rows = fetch_all(sql,params)
    return rows[0] if rows else None

def format_appointment(row):
    return{
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id" : row["slot_id"],
        "reason" : row["reason"],
        "status" : row["status"],
    }

def execute(sql, params=()):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def set_status(appointment_id, status):
    execute("UPDATE appointments SET status = %s WHERE appointment_id = %s", (status, appointment_id))
#======================================================
# calling services
def call_service(method,service,path, body=None, timeout=CALL_TIMEOUT):
    url = SERVICE_URLS[service]+path
    
    try:
        response = requests.request(method, url, json=body, timeout=timeout)
        data = response.json()
    except (requests.exceptions.RequestException,ValueError):
        raise ServiceUnavailableError(service)
    return response.status_code, data

def release_slot(slot_id):
    try:
        status,_ = call_service("PUT", "doctor", f"/api/slots/{slot_id}/release")
        return status == 200
    except ServiceUnavailableError:
        app.logger.error(f"Failed to release slot {slot_id} due to service unavailability")
        return False


def send_notification(appointment_id, notification_type):
    try:
        status, _ = call_service("POST", "notification", f"/api/notifications/send", {"appointment_id": appointment_id, "type": notification_type})
    except ServiceUnavailableError:
        return "FAILED"
    return "SENT" if status == 201 else "FAILED"

def is_positive_int(val):
    return isinstance(val, int) and not isinstance(val, bool) and val > 0


#======================================================
# GET /api/appointments/{id}
#======================================================

@app.route("/api/appointments/<int:appointment_id>", methods=["GET"])
def get_appointment(appointment_id):
    row = fetch_one("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
    if row is None:
        return error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    return jsonify(format_appointment(row)), 200

#======================================================
# GET /api/appointments?patient_id={patient_id} 
#======================================================
@app.route("/api/appointments", methods=["GET"])
def get_appointments_by_patient():
    if request.args.get("doctor_id") is not None:      # F1: doctor dashboard
        return appointments_for_doctor_day()
    
    raw_app = request.args.get("patient_id")
    try:
        patient_id = int(raw_app)
    except (ValueError, TypeError):
        return error_response(400, "VALIDATION_ERROR", "Invalid patient_id parameter")

    if patient_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "patient_id must be a positive integer")

    # use created_at and appointment_id for ordering to break ties
    rows = fetch_all(
        "SELECT * FROM appointments WHERE patient_id = %s ORDER BY created_at DESC, appointment_id DESC",
        (patient_id,)
    )
    return jsonify([format_appointment(row) for row in rows]), 200
    
    
# ======================================================
# POST /api/appointments/book  
# ======================================================

@app.route("/api/appointments/book", methods=["POST"])
def book():


    # --- 1. Validate request body ---
    data = request.get_json(silent=True)

    # valid json body and required fields
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Invalid JSON body")
    for field in ["patient_id", "doctor_id", "slot_id"]:
        if not is_positive_int(data.get(field)):
            return error_response(400, "VALIDATION_ERROR", f"{field} must be a positive integer")
        
    reason = data.get("reason")
    if not isinstance(reason, str):
        return error_response(400, "VALIDATION_ERROR", "reason must be a string")
    if len(reason) > 255:
        return error_response(400, "VALIDATION_ERROR", "reason must not exceed 255 characters")
    patient_id , doctor_id,slot_id= data["patient_id"], data["doctor_id"], data["slot_id"]


    # --- 2. patient must exist ---
    status, patient = call_service("GET", "patient", f"/api/patients/{patient_id}")
    if status == 404:
        return error_response(404, "NOT_FOUND", f"Patient {patient_id} not found")
    if status != 200:
        raise ServiceUnavailableError("patient")


    # --- 3. slot must exist and belong to doctor_id ---
    status, slot  = call_service("GET", "doctor", f"/api/slots/{slot_id}")
    if status == 404:
        return error_response(404, "NOT_FOUND", f"Slot {slot_id} not found")
    if status != 200:
        raise ServiceUnavailableError("doctor")
    if slot.get("doctor_id") != doctor_id:
        return error_response(400, "VALIDATION_ERROR", f"Slot {slot_id} does not belong to doctor {doctor_id}")

    #fetch doctor name and room
    status, doctor = call_service("GET", "doctor", f"/api/doctors/{doctor_id}")
    if status == 404:
        return error_response(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if status != 200:
        raise ServiceUnavailableError("doctor")


    # --- 4. reserve the slot ---
    try:
        status, _ = call_service("PUT", "doctor", f"/api/slots/{slot_id}/reserve")
    except ServiceUnavailableError:
        release_slot(slot_id)   # the reserve may have succeeded before the timeout
        raise
    if status == 409:
        return error_response(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already reserved")
    if status == 404:
        return error_response(404, "NOT_FOUND", f"Slot {slot_id} not found")
    if status != 200:
        release_slot(slot_id)
        raise ServiceUnavailableError("doctor")

    # now slot is booked, any error later will require undoing the booking


    # --- 5. save appointment in the database ---
    try:
        appointment_id = execute(
            "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status)"
            " VALUES (%s, %s, %s, %s, %s)",
            (patient_id, doctor_id, slot_id, reason, "CONFIRMED")
        )
    except mysql.connector.Error as e:
        # undo slot booking
        app.logger.error(f"Database error while saving appointment: {e}. Releasing slot {slot_id}.")
        release_slot(slot_id)
        raise e


    # --- 6. create invoice in billing service ---
    invoice = None
    try:
        status, invoice = call_service("POST", "billing", "/api/billing/invoices", {
            "appointment_id": appointment_id,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
            })

        if status != 201:
            raise ServiceUnavailableError("billing")
    except Exception:
        release_slot(slot_id)
        try:
            set_status(appointment_id, "CANCELLED")
        except mysql.connector.Error as e:
            app.logger.error(f"Database error while cancelling appointment {appointment_id}: {e}")
        return error_response(503, "SERVICE_UNAVAILABLE", "Billing service is unavailable")



    # --- 7. send notification to patient ---
    notification = send_notification(appointment_id, "CONFIRMED")

    # --- 8. return appointment details (201) ---
    return jsonify({
        "appointment_id": appointment_id,
        "status" : "CONFIRMED",
        "doctor": {
            "doctor_id": doctor.get("doctor_id"),
            "name": doctor.get("name"),
            "room": doctor.get("room")
        },
        "slot":{
            "slot_id": slot.get("slot_id"),
            "slot_date": slot.get("slot_date"),
            "start_time": slot.get("start_time"),

        },
        "invoice":{
            "total":invoice.get("total"),
            "insurance_covered":invoice.get("insurance_covered"),
            "booking_fee":invoice.get("booking_fee"),
        },
        "notification": notification
    }), 201

# ======================================================
# Phase 3 helper functions
# ======================================================
def transition_status(appointment_id, from_status, to_status):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
            (to_status, appointment_id, from_status)
        )
        conn.commit()
        return cursor.rowcount == 1
    finally:
        conn.close()

def reserve_slot(slot_id):
    try:
        status, _ = call_service("PUT", "doctor", f"/api/slots/{slot_id}/reserve")
        return status == 200
    except ServiceUnavailableError:
        return False

# ======================================================
# PUT /api/appointments/{id}/cancel 
# ======================================================
@app.route("/api/appointments/<int:appointment_id>/cancel", methods = ["PUT"])
def cancel_appointment(appointment_id):
    # --- 1. laod + check status ---
    appt = fetch_one("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
    if appt is None:
        return error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    if appt["status"] != "CONFIRMED":
        return error_response(409, "INVALID_STATUS" , f"only CONFIRMED appointments can be cancelled (current status: {appt['status']})")
    slot_id = appt["slot_id"]


    # --- 2.set cancelled  ---
    if not transition_status(appointment_id, "CONFIRMED", "CANCELLED"):
        return error_response(409, "INVALID_STATUS" , "Appointment is no longer CONFIRMED")

    
    # --- 3. release the slot ---
    try: 
        status, _ = call_service("PUT", "doctor", f"/api/slots/{slot_id}/release")
        if status >= 500:
            raise ServiceUnavailableError("doctor")
        if status != 200:
            app.logger.warning(f"Release of slot {slot_id} returned {status} while cancelling {appointment_id}")
    except ServiceUnavailableError:
        # if slot release fails undo cancellation and keep status = booked
        transition_status(appointment_id, "CANCELLED" , "CONFIRMED")
        raise


    # --- 4. cancel invoice ---
    try:
        status,_ = call_service("PUT", "billing", f"/api/billing/invoices/{appointment_id}/cancel")
        if status >= 500:
            raise ServiceUnavailableError("billing")
    except ServiceUnavailableError:
        if reserve_slot(slot_id):
            transition_status(appointment_id, "CANCELLED", "CONFIRMED")
        else:
            app.logger.error(f"Appointment {appointment_id} cancelled but its incoice isn't"
                             f"cancelled and slot {slot_id} could not be reserved. Fix manually")

            send_notification(appointment_id, "CANCELLED")
            return jsonify({**format_appointment(
                fetch_one("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))),
                "notification": "SENT"}), 200
        raise

    # --- 5. notify (if failed it doesn't undo cancellation) ---
    notification = send_notification(appointment_id, "CANCELLED")


    # --- 6. return updates appointment ---
    updated = fetch_one("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
    return jsonify({**format_appointment(updated), "notification": notification}), 200



# ======================================================
# PUT /api/appointments/{id}/complete 
# ======================================================
@app.route("/api/appointments/<int:appointment_id>/complete", methods=["PUT"])
def complete_appoitment(appointment_id):
    # --- 1. load + check status ---
    appt = fetch_one("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
    if appt is None:
        return error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    if appt["status"] != "CONFIRMED":
        return error_response(409, "INVALID_STATUS" , f"only CONFIRMED appointments can be completed (current status: {appt['status']})")
    
    
    # --- 2. set COMPLETED ---
    if not transition_status(appointment_id, "CONFIRMED", "COMPLETED"):
            return error_response(409, "INVALID_STATUS" , "Appointment is no longer CONFIRMED")

    
    # --- 3. add one completed visit to patient (for loyality discount) ---
    try:
        status,_ = call_service("PUT", "patient", f"/api/patients/{appt['patient_id']}/visits")
        if status >= 500:
            raise ServiceUnavailableError("patient")
        if status == 404:
            transition_status(appointment_id,"COMPLETED","CONFIRMED")
            return error_response(404, "NOT_FOUND", f"Patient {appt['patient_id']} not found")
        if status != 200:
            raise ServiceUnavailableError("patient")
    except ServiceUnavailableError:
        # if failed undo change
        transition_status(appointment_id,"COMPLETED","CONFIRMED")
        raise

    # --- 4. notify ---
    notification = send_notification(appointment_id, "COMPLETED")

    # --- 5. return 200 ---
    updated = fetch_one("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
    return jsonify({**format_appointment(updated), "notification": notification}), 200

# ======================================================
# Rescheule endpoint
# ======================================================
def move_to_slot(appointment_id, old_slot_id, new_slot_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE appointments SET slot_id = %s "
            "WHERE appointment_id = %s AND status = 'CONFIRMED' AND slot_id = %s",
            (new_slot_id, appointment_id, old_slot_id)
        )
        conn.commit()
        return cursor.rowcount == 1
    finally:
        conn.close()



# ======================================================
# PUT /api/appointments/{id}/reschedule
# ======================================================
@app.route("/api/appointments/<int:appointment_id>/reschedule", methods=["PUT"])
def reschedule(appointment_id):
    # --- 1. validate request body ---
    data = request.get_json(silent= True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Invalid JSON body")
    new_slot_id  = data.get("new_slot_id")
    if not is_positive_int(new_slot_id):
        return error_response(400, "VALIDATION_ERROR", "new_slot_id must be a positive integer")


    # --- 2. load the appointment (must exist with status = CONFIRMED) ---
    appt = fetch_one("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
    if appt is None:
        return error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    if appt["status"] != "CONFIRMED":
        return error_response(409, "INVALID_STATUS", f"Only CONFIRMED appointments can rescheduled (current status {appt['status']})")

    old_slot_id =  appt["slot_id"]
    if new_slot_id == old_slot_id:
        return error_response (400, "VALIDATION_ERROR", "new_slot_id is the same as the current slot id")



    # --- 3. the new slot must exist and belong to the same doctor ---
    status, new_slot = call_service("GET", "doctor", f"/api/slots/{new_slot_id}")
    if status == 404:
        return error_response(404, "NOT_FOUND", f"Slot {new_slot_id} not found")
    if status != 200:
        raise ServiceUnavailableError("doctor")
    if new_slot.get("doctor_id") != appt["doctor_id"]:
        return error_response(400, "VALIDATION_ERROR", f"Slot {new_slot_id} doesn't belong to doctor {appt['doctor_id']}")


    # --- 4. reserve the new slot first ---
    status, _ = call_service("PUT", "doctor", f"/api/slots/{new_slot_id}/reserve")
    if status == 409:
        return error_response(409, "SLOT_NOT_AVAILABLE", f"Slot {new_slot_id} is already booked")
    if status == 404:
        return error_response(404, "NOT_FOUND", f"Slot {new_slot_id} not found")
    if status != 200:
        raise ServiceUnavailableError("doctor")

    # from here the new slot is reserved and any failure must roll back (release slot)


    # --- 5. release the old slot (409 means it's already available) ---
    try:
        status, _ = call_service("PUT", "doctor", f"/api/slots/{old_slot_id}/release")
        if status >= 500:
            raise ServiceUnavailableError("doctor")
        if status != 200:
            app.logger.warning(f"Release of old slot {old_slot_id} returned {status}"
                               f"while rescheduling {appointment_id}")
    except ServiceUnavailableError:
        release_slot(new_slot_id) # undo step 4 (reservation)
        raise

    # --- 6. point the appointment at the new slot (only if it's still CONFIRMED on the old slot) ---
    try: 
        moved  =move_to_slot(appointment_id, old_slot_id, new_slot_id)

    # if failed put both slots back as they were
    except mysql.connector.Error:
        reserve_slot(old_slot_id)
        release_slot(new_slot_id)
        raise

    if not moved: # another cancel/reschedule happened at the same time (release new slot)
        release_slot(new_slot_id)
        return error_response(409, "INVALID_STATUS", "Appointment is no longer CONFIRMED on its original slot")


    # --- 7. notify patient ---
    notification = send_notification(appointment_id, "RESCHEDULED")

    # --- 8. return the updates appointment (invoice is the same) ---
    updated = fetch_one("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
    return jsonify({**format_appointment(updated), "notification": notification}), 200


# ======================================================
# F1: GET /api/appointments?doctor_id=1&date=2026-12-27
# (called from get_appointments_by_patient)
# ======================================================
def appointments_for_doctor_day():
    # --- 1. validate doctor_id and date ---
    try:
        doctor_id = int(request.args.get("doctor_id"))
    except(ValueError, TypeError):
        return error_response(400,"VALIDATION_ERROR", "Invalid dcotor_id parameter")
    if doctor_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "doctor_id must be a positive integer")

    try:
        day = datetime.strptime(request.args.get("date"), "%Y-%m-%d").date().isoformat()
    except (ValueError, TypeError):
        return error_response(400, "VALIDATION_ERROR", "date is required and must be YYYY-MM-DD")

    # --- 2. doctor must exist ---
    status, _ = call_service("GET", "doctor", f"/api/doctors/{doctor_id}")
    if status == 404:
        return error_response(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if status != 200:
        raise ServiceUnavailableError("doctor")

    # --- 3. get doctor's appointments ---
    rows = fetch_all(
        "SELECT * FROM appointments WHERE doctor_id = %s ORDER BY appointment_id",
        (doctor_id,)
    )

    slot_cache = {}
    patient_cache = {}
    result = []

    for row in rows:
        slot_id = row["slot_id"]
        if slot_id not in slot_cache:
            status, slot = call_service("GET", "doctor", f"/api/slots/{slot_id}")
            if status == 404:
                slot_cache[slot_id] = None
            elif status != 200:
                raise ServiceUnavailableError("doctor")
            else:
                slot_cache[slot_id] = slot
        slot = slot_cache[slot_id]




        # --- 4. keep only appointments whose slot is on the requested date ---
        if slot is None or slot.get("slot_date") != day:
            continue

        patient_id = row["patient_id"]
        if patient_id not in patient_cache:
            status, patient = call_service("GET", "patient", f"/api/patients/{patient_id}")
            if status == 200:
                    patient_cache[patient_id] = patient.get("name")
            elif status == 404:
                patient_cache[patient_id] = None
            else:
                raise ServiceUnavailableError("patient")

        item = format_appointment(row)
        item["patient_name"] = patient_cache[patient_id]
        item["slot_date"] = slot.get("slot_date")
        item["start_time"] = slot.get("start_time")
        result.append(item)
    
    # --- 5. order by date earliest first ---
    result.sort(key=lambda a: (a["start_time"], a["appointment_id"]))
    return jsonify(result), 200



# ------------ Health Check (phase 1) ------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "appointment", "status": "UP"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=SERVICE_PORT, debug=False)
