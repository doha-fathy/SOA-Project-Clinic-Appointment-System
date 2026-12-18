# ===== Service =====
SERVICE_NAME = "billing"
PORT = 5003

# ===== Team parameters (T = 19) =====
T = 19
CLINIC_NAME = f"MediBook-{T}"
BOOKING_FEE = 20 + T                  # 39
LOYALTY_THRESHOLD = 3 + (T % 3)       # 4
LOYALTY_DISCOUNT_PERCENT = 10

# ===== Database =====
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": "123456",
    "database": "clinic_system",
    "connection_timeout": 1
}

# ===== Other services =====
DOCTOR_URL = "http://127.0.0.1:5002"
PATIENT_URL = "http://127.0.0.1:5004"
REQUEST_TIMEOUT = 3