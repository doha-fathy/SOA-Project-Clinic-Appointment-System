import os
# ===== Service =====
SERVICE_NAME = "notification"
PORT = 5005

# ===== Team parameters (T = 19) =====
T = 19
CLINIC_NAME = f"MediBook-{T}"

# ===== Database =====
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": os.getenv("CLINIC_DB_PASSWORD", "123456"),
    "database": "clinic_system",
}

# ===== Other services =====
APPOINTMENT_URL = "http://127.0.0.1:5001"
DOCTOR_URL = "http://127.0.0.1:5002"
BILLING_URL = "http://127.0.0.1:5003"
PATIENT_URL = "http://127.0.0.1:5004"
REQUEST_TIMEOUT = 3
