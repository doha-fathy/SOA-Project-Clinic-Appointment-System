"""
Billing Service (port 5003)

Owns the tables: insurance_plans, invoices.
Calls other services over REST: Doctor (fee) and Patient (plan + visits).
It never reads the doctors/patients tables directly.
"""

from decimal import Decimal, ROUND_HALF_UP

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import mysql.connector
from mysql.connector import Error as MySQLError
import requests

import config  # all settings live here: DB, URLs, T, booking fee, loyalty rule

app = Flask(__name__)

# Smallest money unit (2 decimal places). Used to round every amount.
CENT = Decimal("0.01")


# ======================================================================
# Helpers
# ======================================================================

class ApiError(Exception):
    """
    A deliberate error that we raise from anywhere in the code.
    The handler below converts it into the required JSON error format.
    This lets helper functions (like calculate_price) fail cleanly
    without having to return error responses by hand.
    """

    def __init__(self, code, message, status):
        super().__init__(message)
        self.code = code        # machine-readable code, e.g. "NOT_FOUND"
        self.message = message  # human-readable text
        self.status = status    # HTTP status code, e.g. 404


def error_response(code, message, status):
    """Build the single error format required by the assignment."""
    return jsonify({"error": {"code": code, "message": message}}), status


def get_connection():
    """Open a new MySQL connection using the settings from config.py."""
    return mysql.connector.connect(**config.DB_CONFIG)


def money(value):
    """
    Round any number to exactly 2 decimals using Decimal.
    ROUND_HALF_UP means 0.125 -> 0.13 (the usual school rounding).
    """
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def is_positive_int(value):
    """
    True only for real positive integers.
    bool is excluded because in Python True is technically an int (True == 1).
    """
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


# ======================================================================
# Error handlers: every error must be JSON, never an HTML page
# ======================================================================

@app.errorhandler(ApiError)
def handle_api_error(e):
    # Our own deliberate errors (validation, not found, conflict, 503...)
    return error_response(e.code, e.message, e.status)


@app.errorhandler(HTTPException)
def handle_http_error(e):
    # Errors raised by Flask itself: unknown URL (404), wrong method (405)...
    codes = {
        400: "VALIDATION_ERROR",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
    }
    return error_response(codes.get(e.code, "HTTP_ERROR"), e.description, e.code)


@app.errorhandler(MySQLError)
def handle_db_error(e):
    # Database is down or the credentials are wrong -> 503, never crash.
    app.logger.exception(e)
    return error_response("SERVICE_UNAVAILABLE", "Database is unavailable", 503)


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    # Safety net: any bug we did not expect becomes a clean 500 JSON reply.
    app.logger.exception(e)
    return error_response("INTERNAL_SERVER_ERROR",
                          "An unexpected internal server error occurred", 500)


# ======================================================================
# Calling other services
# ======================================================================

def fetch_json(url, what, entity_id):
    """
    Send a GET request to another service and return its JSON body.

    Rules (from the assignment):
      - timeout=3 seconds so we never wait forever.
      - 404 from the other service -> we answer 404 (that entity is unknown).
      - service down / timeout / any other failure -> we answer 503.
    """
    try:
        r = requests.get(url, timeout=config.REQUEST_TIMEOUT)
    except requests.exceptions.RequestException:
        # Covers: connection refused (service down), timeout, DNS errors...
        raise ApiError("SERVICE_UNAVAILABLE",
                       f"{what} service is unavailable", 503)

    if r.status_code == 404:
        raise ApiError("NOT_FOUND", f"{what} {entity_id} not found", 404)

    if r.status_code != 200:
        # The other service answered, but with an error we cannot use.
        raise ApiError("SERVICE_UNAVAILABLE",
                       f"{what} service returned an error", 503)

    try:
        return r.json()
    except ValueError:
        # The reply was not valid JSON.
        raise ApiError("SERVICE_UNAVAILABLE",
                       f"{what} service sent an invalid reply", 503)


# ======================================================================
# Business logic: the price calculation
# ======================================================================

def calculate_price(patient_id, doctor_id):
    """
    Calculate what the patient pays. Steps (T = 19 -> booking fee 39,
    loyalty threshold 4):

      1. fee               = doctor's consultation_fee
      2. loyalty_discount  = 10% of fee if completed_visits >= threshold, else 0
      3. after_discount    = fee - loyalty_discount
      4. insurance_covered = after_discount * coverage_percent / 100,
                             capped at max_coverage (0 if no insurance plan)
      5. booking_fee       = 20 + T (never covered by insurance)
      6. total             = after_discount - insurance_covered + booking_fee

    Everything is calculated with Decimal (not float) to avoid errors such as
    0.1 + 0.2 = 0.30000000000000004.
    """

    # --- Get the data we need from the other services (REST calls) ---
    patient = fetch_json(
        f"{config.PATIENT_URL}/api/patients/{patient_id}", "Patient", patient_id)
    doctor = fetch_json(
        f"{config.DOCTOR_URL}/api/doctors/{doctor_id}", "Doctor", doctor_id)

    try:
        # JSON gives us a float, so convert via str() first.
        # Decimal(600.1) can give 600.10000000000002273...,
        # but Decimal("600.1") is exact.
        fee = money(Decimal(str(doctor["consultation_fee"])))
        completed_visits = int(patient.get("completed_visits") or 0)
    except (KeyError, ValueError, ArithmeticError):
        # A required field is missing or has a wrong type.
        raise ApiError("SERVICE_UNAVAILABLE",
                       "Unexpected data from Doctor/Patient service", 503)

    # May be None when the patient has no insurance.
    plan_code = patient.get("insurance_plan_code")

    # --- Step 2: loyalty discount ---
    if completed_visits >= config.LOYALTY_THRESHOLD:
        # Example: fee 600 * 10 / 100 = 60.00
        loyalty_discount = money(
            fee * Decimal(config.LOYALTY_DISCOUNT_PERCENT) / Decimal(100))
    else:
        loyalty_discount = Decimal("0.00")

    # --- Step 3: price after the loyalty discount ---
    after_discount = fee - loyalty_discount

    # --- Step 4: insurance coverage (the plan is read from OUR own table) ---
    insurance_covered = Decimal("0.00")
    if plan_code:
        conn = get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT coverage_percent, max_coverage "
                "FROM insurance_plans WHERE plan_code = %s",
                (plan_code,),  # parameterized SQL: never join strings
            )
            plan = cursor.fetchone()
        finally:
            conn.close()

        if plan is not None:
            # Percentage of the discounted price that insurance pays.
            covered = after_discount * Decimal(plan["coverage_percent"]) / Decimal(100)
            # Insurance never pays more than the per-visit cap.
            covered = min(covered, Decimal(plan["max_coverage"]))
            insurance_covered = money(covered)

    # --- Steps 5 and 6: booking fee and final total ---
    booking_fee = money(Decimal(config.BOOKING_FEE))
    total = money(after_discount - insurance_covered + booking_fee)

    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": fee,
        "loyalty_discount": loyalty_discount,
        "insurance_plan": plan_code,
        "insurance_covered": insurance_covered,
        "booking_fee": booking_fee,
        "total": total,
    }


def price_to_json(price):
    """
    jsonify cannot serialize Decimal, so convert every money field to float
    right before sending the response. (Calculations stay in Decimal.)
    """
    out = dict(price)
    for key in ("consultation_fee", "loyalty_discount",
                "insurance_covered", "booking_fee", "total"):
        out[key] = float(out[key])
    return out


def read_ids(*fields):
    """
    Read the JSON request body and make sure each requested field exists
    and is a positive integer. Returns the values in the same order.
    Raises a 400 VALIDATION_ERROR otherwise.
    """
    # silent=True -> returns None instead of crashing on invalid JSON
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError("VALIDATION_ERROR", "Request body must be JSON", 400)

    for field in fields:
        if field not in body or not is_positive_int(body[field]):
            raise ApiError(
                "VALIDATION_ERROR",
                f"'{field}' is required and must be a positive integer",
                400)

    return [body[f] for f in fields]


def invoice_row_to_json(row):
    """Convert one invoices table row (with Decimal/datetime) to plain JSON types."""
    return {
        "invoice_id": row["invoice_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "consultation_fee": float(row["consultation_fee"]),
        "loyalty_discount": float(row["loyalty_discount"]),
        "insurance_covered": float(row["insurance_covered"]),
        "booking_fee": float(row["booking_fee"]),
        "total": float(row["total"]),
        "status": row["status"],
        # datetime cannot be serialized directly, so turn it into text
        "created_at": row["created_at"].isoformat(sep=" ")
        if row["created_at"] else None,
    }


# ======================================================================
# Endpoints
# ======================================================================

@app.get("/health")
def health():
    # Used by other services/teammates to check that Billing is running.
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"}), 200


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
    """Return one insurance plan. The Patient service calls this on register."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)  # rows come back as dicts
        cursor.execute(
            "SELECT plan_code, plan_name, coverage_percent, max_coverage "
            "FROM insurance_plans WHERE plan_code = %s",
            (plan_code,),
        )
        row = cursor.fetchone()  # one row, or None if nothing matched
    finally:
        conn.close()  # always close, even if an error happened

    if row is None:
        raise ApiError("NOT_FOUND", f"Insurance plan '{plan_code}' not found", 404)

    return jsonify({
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": float(row["coverage_percent"]),  # Decimal -> float
        "max_coverage": float(row["max_coverage"]),
    }), 200


@app.post("/api/billing/quote")
def quote():
    """
    Show the price breakdown BEFORE booking.
    Nothing is saved to the database. Used by the JSP booking page.
    """
    patient_id, doctor_id = read_ids("patient_id", "doctor_id")
    price = calculate_price(patient_id, doctor_id)
    return jsonify(price_to_json(price)), 200


@app.post("/api/billing/invoices")
def create_invoice():
    """
    Same calculation as quote, but the result is SAVED as an invoice.
    Called by the Appointment service during booking.
    """
    appointment_id, patient_id, doctor_id = read_ids(
        "appointment_id", "patient_id", "doctor_id")

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)

        # Friendly check first: does this appointment already have an invoice?
        cursor.execute(
            "SELECT invoice_id FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        if cursor.fetchone() is not None:
            raise ApiError("INVOICE_EXISTS",
                           f"Appointment {appointment_id} already has an invoice",
                           409)

        price = calculate_price(patient_id, doctor_id)

        try:
            cursor.execute(
                "INSERT INTO invoices (appointment_id, patient_id, "
                "consultation_fee, loyalty_discount, insurance_covered, "
                "booking_fee, total, status) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, 'ISSUED')",
                (appointment_id, patient_id, price["consultation_fee"],
                 price["loyalty_discount"], price["insurance_covered"],
                 price["booking_fee"], price["total"]),
            )
            conn.commit()  # without commit the INSERT is lost
        except mysql.connector.IntegrityError:
            # Safety net: if two identical requests arrive at the same moment,
            # the UNIQUE constraint on appointment_id rejects the second one.
            conn.rollback()
            raise ApiError("INVOICE_EXISTS",
                           f"Appointment {appointment_id} already has an invoice",
                           409)

        invoice_id = cursor.lastrowid  # id MySQL generated for the new row
    finally:
        conn.close()

    body = price_to_json(price)
    body["invoice_id"] = invoice_id
    body["appointment_id"] = appointment_id
    body["status"] = "ISSUED"
    return jsonify(body), 201  # 201 = created


@app.get("/api/billing/invoices/<int:appointment_id>")
def get_invoice(appointment_id):
    """Return the invoice of one appointment. Used by the Notification service."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        row = cursor.fetchone()
    finally:
        conn.close()

    if row is None:
        raise ApiError("NOT_FOUND",
                       f"Invoice for appointment {appointment_id} not found", 404)
    return jsonify(invoice_row_to_json(row)), 200


@app.put("/api/billing/invoices/<int:appointment_id>/cancel")
def cancel_invoice(appointment_id):
    """
    Mark an invoice as CANCELLED. Called by the Appointment service on cancel.
    Only an ISSUED invoice can be cancelled (otherwise 409 INVALID_STATUS).
    """
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        row = cursor.fetchone()

        if row is None:
            raise ApiError("NOT_FOUND",
                           f"Invoice for appointment {appointment_id} not found",
                           404)
        if row["status"] != "ISSUED":
            raise ApiError("INVALID_STATUS",
                           "Only an ISSUED invoice can be cancelled", 409)

        # The "AND status = 'ISSUED'" part makes the update safe even if two
        # cancel requests arrive at the same time.
        cursor.execute(
            "UPDATE invoices SET status = 'CANCELLED' "
            "WHERE appointment_id = %s AND status = 'ISSUED'",
            (appointment_id,),
        )
        conn.commit()
        row["status"] = "CANCELLED"  # reflect the change in the reply
    finally:
        conn.close()

    return jsonify(invoice_row_to_json(row)), 200


if __name__ == "__main__":
    # host 0.0.0.0 lets other services/machines reach it; port comes from config
    app.run(host="0.0.0.0", port=config.PORT, debug=False)
