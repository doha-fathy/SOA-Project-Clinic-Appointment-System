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
APPOINTMENT_URL = "http://localhost:5001"
DOCTOR_URL = "http://localhost:5002"
BILLING_URL = "http://localhost:5003"
PATIENT_URL = "http://localhost:5004"
REQUEST_TIMEOUT = 3
