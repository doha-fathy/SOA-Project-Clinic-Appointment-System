from datetime import datetime
from decimal import Decimal, InvalidOperation
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import mysql.connector
from mysql.connector import Error as MySQLError
import requests

import config

app = Flask(__name__)

VALID_NOTIFICATION_TYPES = {"CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"}


# ---------- Helpers ----------

def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def get_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def call_service_get(url, service_label, not_found_message):
    try:
        res = requests.get(url, timeout=config.REQUEST_TIMEOUT)
    except requests.RequestException:
        return None, error_response(
            "SERVICE_UNAVAILABLE",
            f"{service_label} service is unavailable",
            503,
        )

    if res.status_code == 404:
        return None, error_response("NOT_FOUND", not_found_message, 404)

    if res.status_code != 200:
        return None, error_response(
            "SERVICE_UNAVAILABLE",
            f"{service_label} service returned status {res.status_code}",
            503,
        )

    try:
        data = res.json()
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object")
        return data, None
    except ValueError:
        return None, error_response(
            "SERVICE_UNAVAILABLE",
            f"Invalid JSON object from {service_label} service",
            503,
        )


def build_messages(notif_type, appointment_id, patient_name, doctor_name, room, slot_date, start_time, total=None):
    clinic = config.CLINIC_NAME

    if notif_type == "CONFIRMED":
        amount_str = f"{total:.2f}"
        subject = f"[{clinic}] Appointment #{appointment_id} confirmed"
        email_body = (
            f"Dear {patient_name}, your appointment with {doctor_name} "
            f"is on {slot_date} at {start_time}, room {room}. "
            f"Amount due: {amount_str} EGP."
        )
        sms_text = (
            f"{clinic}: Appt #{appointment_id} confirmed "
            f"{slot_date} {start_time}. Pay {amount_str} EGP."
        )
    elif notif_type == "CANCELLED":
        subject = f"[{clinic}] Appointment #{appointment_id} cancelled"
        email_body = (
            f"Dear {patient_name}, your appointment with {doctor_name} "
            f"on {slot_date} at {start_time}, room {room} has been cancelled."
        )
        sms_text = f"{clinic}: Appt #{appointment_id} cancelled ({slot_date} {start_time})."
    elif notif_type == "COMPLETED":
        subject = f"[{clinic}] Appointment #{appointment_id} completed"
        email_body = (
            f"Dear {patient_name}, thank you for visiting {doctor_name} "
            f"on {slot_date} at {start_time}, room {room}. "
            f"Your appointment is marked as completed."
        )
        sms_text = f"{clinic}: Appt #{appointment_id} completed ({slot_date} {start_time})."
    else:  # RESCHEDULED
        subject = f"[{clinic}] Appointment #{appointment_id} rescheduled"
        email_body = (
            f"Dear {patient_name}, your appointment with {doctor_name} "
            f"has been rescheduled to {slot_date} at {start_time}, room {room}."
        )
        sms_text = f"{clinic}: Appt #{appointment_id} rescheduled to {slot_date} {start_time}."

    return subject, email_body, sms_text


# ---------- Error handlers ----------

@app.errorhandler(HTTPException)
def handle_http_error(e):
    codes = {
        400: "VALIDATION_ERROR",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
    }
    code = codes.get(e.code, "HTTP_ERROR")
    return error_response(code, e.description, e.code)


@app.errorhandler(MySQLError)
def handle_db_error(e):
    app.logger.exception(e)
    return error_response("SERVICE_UNAVAILABLE", "Database is unavailable", 503)


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception(e)
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


# ---------- Endpoints ----------

@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"}), 200


@app.post("/api/notifications/send")
def send_notification():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    appointment_id = data.get("appointment_id")
    notif_type = data.get("type")

    if (
        not isinstance(appointment_id, int)
        or isinstance(appointment_id, bool)
        or not 1 <= appointment_id <= 2147483647
    ):
        return error_response(
            "VALIDATION_ERROR",
            "appointment_id must be a positive integer",
            400,
        )

    if not isinstance(notif_type, str) or notif_type.strip() not in VALID_NOTIFICATION_TYPES:
        return error_response(
            "VALIDATION_ERROR",
            "type must be one of CONFIRMED, CANCELLED, COMPLETED, RESCHEDULED",
            400,
        )
    notif_type = notif_type.strip()

    # 1. Call Appointment Service
    appointment, err = call_service_get(
        f"{config.APPOINTMENT_URL}/api/appointments/{appointment_id}",
        "Appointment",
        f"Appointment {appointment_id} not found",
    )
    if err:
        return err

    try:
        patient_id = appointment["patient_id"]
        doctor_id = appointment["doctor_id"]
        slot_id = appointment["slot_id"]
        if any(type(value) is not int or not 1 <= value <= 2147483647
               for value in (patient_id, doctor_id, slot_id)):
            raise ValueError("Invalid appointment IDs")
    except (KeyError, ValueError):
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Appointment response missing or invalid required fields",
            503,
        )

    # 2. Call Patient Service
    patient, err = call_service_get(
        f"{config.PATIENT_URL}/api/patients/{patient_id}",
        "Patient",
        f"Patient {patient_id} not found",
    )
    if err:
        return err

    # 3a. Call Doctor & Schedule Service for doctor details
    doctor, err = call_service_get(
        f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
        "Doctor & Schedule",
        f"Doctor {doctor_id} not found",
    )
    if err:
        return err

    # 3b. Call Doctor & Schedule Service for slot details
    slot, err = call_service_get(
        f"{config.DOCTOR_URL}/api/slots/{slot_id}",
        "Doctor & Schedule",
        f"Slot {slot_id} not found",
    )
    if err:
        return err

    # 4. For CONFIRMED only, call Billing Service to get invoice total
    total = None
    if notif_type == "CONFIRMED":
        invoice, err = call_service_get(
            f"{config.BILLING_URL}/api/billing/invoices/{appointment_id}",
            "Billing",
            f"Invoice for appointment {appointment_id} not found",
        )
        if err:
            return err

        try:
            total = Decimal(str(invoice["total"]))
            if not total.is_finite() or total < 0:
                raise ValueError("Invalid invoice total")
        except (KeyError, InvalidOperation, ValueError):
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Billing response missing or invalid total field",
                503,
            )

    try:
        patient_name = patient["name"]
        email = patient["email"]
        phone = patient["phone"]
        doctor_name = doctor["name"]
        room = doctor.get("room") or "N/A"
        slot_date = slot["slot_date"]
        start_time = slot["start_time"]
    except KeyError:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Upstream service response missing required fields",
            503,
        )

    # 5. Build EMAIL & SMS, log both rows, then print to the console
    subject, email_body, sms_text = build_messages(
        notif_type=notif_type,
        appointment_id=appointment_id,
        patient_name=patient_name,
        doctor_name=doctor_name,
        room=room,
        slot_date=slot_date,
        start_time=start_time,
        total=total,
    )

    email_log_message = f"Subject: {subject} | Body: {email_body}"

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = """
            INSERT INTO notification_log (appointment_id, patient_id, channel, type, message)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(sql, (appointment_id, patient_id, "EMAIL", notif_type, email_log_message))
        cursor.execute(sql, (appointment_id, patient_id, "SMS", notif_type, sms_text))
        conn.commit()
    except MySQLError:
        if conn is not None:
            conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    print(f"EMAIL TO: {email}", flush=True)
    print(f"Subject: {subject}", flush=True)
    print(f"Body: {email_body}", flush=True)
    print(f"SMS TO: {phone} | {sms_text}", flush=True)

    return jsonify({"logged": 2}), 201


@app.get("/api/notifications")
def get_notifications():
    raw_patient_id = request.args.get("patient_id", "")
    try:
        if not raw_patient_id.isascii() or not raw_patient_id.isdecimal():
            raise ValueError
        patient_id = int(raw_patient_id)
        if not 1 <= patient_id <= 2147483647:
            raise ValueError
    except ValueError:
        return error_response(
            "VALIDATION_ERROR",
            "patient_id query parameter is required and must be a positive integer",
            400,
        )

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT notification_id, appointment_id, patient_id, channel, type, message, sent_at
            FROM notification_log
            WHERE patient_id = %s
            ORDER BY sent_at DESC, notification_id DESC
            """,
            (patient_id,),
        )
        rows = cursor.fetchall()
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    for row in rows:
        if isinstance(row.get("sent_at"), datetime):
            row["sent_at"] = row["sent_at"].isoformat()

    return jsonify(rows), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)