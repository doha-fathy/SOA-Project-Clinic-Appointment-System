from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
import mysql.connector
from mysql.connector import Error as MySQLError

import config

app = Flask(__name__)


# ---------- Helpers ----------

def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def get_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)
