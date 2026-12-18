
import mysql.connector
import requests
import re

from flask import Flask, jsonify, request
from database import get_connection
from config import SERVICE_PORT, SERVICE_URLS, CALL_TIMEOUT
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)


# ------------ Standard Error Format ------------
def error_response(status, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


# ------------ Global Error Handlers ------------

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

def close_database(cursor, connection):
    if cursor is not None:
        cursor.close()

    if connection is not None:
        connection.close()


# ------------ 1. Register Patient ------------
@app.route("/api/patients/register", methods=["POST"])
def register_patient():

    # Get JSON data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            400, "VALIDATION_ERROR", "Request body must be a JSON object"
        )

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")
    insurance_plan_code = data.get("insurance_plan_code")

    # Validate required fields
    if not all([name, email, phone, password]):
        return error_response(
            400, "VALIDATION_ERROR", "Name, email, phone and password are required"
        )

    # Validate name
    if not isinstance(name, str) or not name.strip():
        return error_response(400, "VALIDATION_ERROR", "Name cannot be empty")

    name = name.strip()

    # Validate email
    if not isinstance(email, str) or "@" not in email:
        return error_response(400, "VALIDATION_ERROR", "Invalid email address")

    email = email.strip()

    # Validate phone
    if not isinstance(phone, str) or not re.fullmatch(r"01\d{9}", phone):
        return error_response(
            400, "VALIDATION_ERROR",
            "Phone must contain 11 digits and start with 01"
        )

    # Validate password
    if not isinstance(password, str) or len(password.strip()) < 6:
        return error_response(
            400, "VALIDATION_ERROR",
            "Password must be at least 6 characters"
        )
    password = password.strip()

    # Validate optional insurance plan
    if insurance_plan_code is not None:

        if not isinstance(insurance_plan_code, str) or not insurance_plan_code.strip():
            return error_response(
                400, "VALIDATION_ERROR",
                "Insurance plan code cannot be empty"
            )

        insurance_plan_code = insurance_plan_code.strip()

        try:
            response = requests.get(
                f"{SERVICE_URLS['billing']}/api/billing/plans/{insurance_plan_code}",
                timeout=CALL_TIMEOUT
            )

            if response.status_code == 404:
                return error_response(
                    400, "VALIDATION_ERROR",
                    "Insurance plan does not exist"
                )

            if response.status_code != 200:
                if response.status_code == 503:
                    return error_response(
                        503, "SERVICE_UNAVAILABLE",
                        "Database connection failed"
                    )
                return error_response(
                    503, "SERVICE_UNAVAILABLE",
                    "Billing Service is unavailable"
                )

        except requests.RequestException:
            return error_response(
                503, "SERVICE_UNAVAILABLE",
                "Could not connect to Billing Service"
            )

    # Hash password before storing it
    password_hash = generate_password_hash(password)

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """INSERT INTO patients
               (name, email, phone, password_hash, insurance_plan_code)
               VALUES (%s, %s, %s, %s, %s)""",
            (name, email, phone, password_hash, insurance_plan_code)
        )

        patient_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "patient_id": patient_id,
            "name": name,
            "email": email,
            "phone": phone,
            "insurance_plan_code": insurance_plan_code,
            "completed_visits": 0
        }), 201

    except mysql.connector.IntegrityError as e:
        if connection is not None:
            connection.rollback()

        if e.errno == 1062:
            return error_response(
                409, "EMAIL_EXISTS", "Email is already registered"
            )

        return error_response(
            503, "SERVICE_UNAVAILABLE", "Database operation failed"
        )

    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()

        return error_response(
            503, "SERVICE_UNAVAILABLE", "Database operation failed"
        )

    finally:
        close_database(cursor, connection)



# ------------ 2. Patient Login ------------
@app.route("/api/patients/login", methods=["POST"])
def login_patient():

    # Get JSON data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            400, "VALIDATION_ERROR",
            "Request body must be a JSON object"
        )

    email = data.get("email")
    password = data.get("password")

    # Validate required fields
    if not email or not password:
        return error_response(
            400, "VALIDATION_ERROR",
            "Email and password are required"
        )

    # Validate email
    if not isinstance(email, str) or "@" not in email:
        return error_response(
            400, "VALIDATION_ERROR",
            "Invalid email address"
        )

    # Validate password type
    if not isinstance(password, str) or len(password.strip()) < 6:
        return error_response(
            400, "VALIDATION_ERROR",
            "Password must be a string of at least 6 characters"
        )

    email = email.strip()
    password = password.strip()

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Find patient by email
        cursor.execute(
            """SELECT patient_id, name, password_hash
               FROM patients
               WHERE email = %s""",
            (email,)
        )

        patient = cursor.fetchone()

        # Check if patient exists and password is correct
        if patient is None or not check_password_hash(
            patient["password_hash"], password
        ):
            return error_response(
                401, "INVALID_CREDENTIALS",
                "Invalid email or password"
            )

        # Successful login
        return jsonify({
            "patient_id": patient["patient_id"],
            "name": patient["name"]
        }), 200

    except mysql.connector.Error:
        app.logger.exception("Database connection/query error")
        return error_response(
            503, "SERVICE_UNAVAILABLE",
            "Database connection failed"
        )

    finally:
        close_database(cursor, connection)


# ------------ 3. Get Patient Profile ------------
@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Get patient information
        cursor.execute(
            """
            SELECT patient_id, name, email, phone,
                   insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,)
        )

        patient = cursor.fetchone()

        # Check if patient exists
        if patient is None:
            return error_response(
                404,
                "NOT_FOUND",
                "Patient not found"
            )

        return jsonify(patient), 200

    except mysql.connector.Error:
        app.logger.exception("Database connection/query error")

        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Database connection failed"
        )

    finally:
        close_database(cursor, connection)


# ------------ 4. Update Patient Visits ------------
@app.route("/api/patients/<int:patient_id>/visits", methods=["PUT"])
def update_patient_visits(patient_id):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Increment completed visits
        cursor.execute(
            """
            UPDATE patients
            SET completed_visits = completed_visits + 1
            WHERE patient_id = %s
            """,
            (patient_id,)
        )

        # Check if patient exists
        if cursor.rowcount == 0:
            connection.rollback()

            return error_response(
                404,
                "NOT_FOUND",
                "Patient not found"
            )

        connection.commit()

        return jsonify({
            "message": "Patient visits updated successfully",
            "patient_id": patient_id
        }), 200

    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()

        app.logger.exception("Database connection/query error")

        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Database operation failed"
        )

    finally:
        close_database(cursor, connection)


# ------------ 5. Get Patient Appointments ------------
@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET"])
def get_patient_appointments(patient_id):

    connection = None
    cursor = None

    # get the patient profile from our own table
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT patient_id, name, email, phone,
                   insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,)
        )

        patient = cursor.fetchone()

    except mysql.connector.Error:
        app.logger.exception("Database connection/query error")

        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Database connection failed"
        )

    finally:
        # close the DB before calling another service
        close_database(cursor, connection)

    if patient is None:
        return error_response(
            404,
            "NOT_FOUND",
            "Patient not found"
        )

    # get the patient's appointments from the Appointment Service
    try:
        response = requests.get(
            f"{SERVICE_URLS['appointment']}/api/appointments",
            params={"patient_id": patient_id},
            timeout=CALL_TIMEOUT
        )

        if response.status_code != 200:
            return error_response(
                503,
                "SERVICE_UNAVAILABLE",
                "Appointment Service is unavailable"
            )

        appointments = response.json()

    except (requests.RequestException, ValueError):
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Could not connect to Appointment Service"
        )

    # profile + appointments (newest first, as returned by Appointment)
    patient["appointments"] = appointments

    return jsonify(patient), 200

# ------------ Health Check ------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "Patient Service",
        "status": "UP"
    }), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=SERVICE_PORT,
        debug=False
    )
