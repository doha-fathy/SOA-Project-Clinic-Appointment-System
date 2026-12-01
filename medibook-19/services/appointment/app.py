from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from config import SERVICE_PORT

app = Flask(__name__)


# ------------ Standard Error Format ------------
def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(HTTPException)
def handle_http_error(e):
    if e.code == 404:
        return error_response(404, "NOT_FOUND", "Resource not found")
    if e.code and e.code < 500:
        return error_response(e.code, "VALIDATION_ERROR", e.description)
    return error_response(e.code or 500, "INTERNAL_ERROR", "Unexpected server error")


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception("Unexpected error")
    return error_response(500, "INTERNAL_ERROR", "Unexpected server error")


# ------------ Health Check ------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "appointment", "status": "UP"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=SERVICE_PORT, debug=False)
