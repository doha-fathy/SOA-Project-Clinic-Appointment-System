from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
import mysql.connector
from mysql.connector import Error as MySQLError

import config

app = Flask(__name__)


# ---------- Helpers ----------

def error_response(code, message, status):
    """ Helper function to create a JSON error response. """
    return jsonify({"error": {"code": code, "message": message}}), status


def get_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


# ---------- Error handlers  ----------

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


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT plan_code, plan_name, coverage_percent, max_coverage "
            "FROM insurance_plans WHERE plan_code = %s",
            (plan_code,),
        )
        row = cursor.fetchone()
    finally:
        conn.close()

    if row is None:
        return error_response(
            "NOT_FOUND", f"Insurance plan '{plan_code}' not found", 404
        )

    return jsonify({
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": float(row["coverage_percent"]),
        "max_coverage": float(row["max_coverage"]),
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=True)