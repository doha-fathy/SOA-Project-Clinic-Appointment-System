# Database Configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "clinic_user",
    "password": "123456",
    "database": "clinic_system",
    "port": 3306
}

# Team Configuration
TEAM_NUMBER = 19
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)

# Appointment Service Configuration
SERVICE_PORT = 5001

SERVICE_URLS = {
    "doctor": "http://127.0.0.1:5002",
    "billing": "http://127.0.0.1:5003",
    "patient": "http://127.0.0.1:5004",
    "notification": "http://127.0.0.1:5005",
}
CALL_TIMEOUT = 3  # seconds, used with requests.get/put/post(..., timeout=CALL_TIMEOUT)