# Database Configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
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
    "doctor": "http://localhost:5002",
    "billing": "http://localhost:5003",
    "patient": "http://localhost:5004",
    "notification": "http://localhost:5005",
}
CALL_TIMEOUT = 3  # seconds, used with requests.get/put/post(..., timeout=CALL_TIMEOUT)