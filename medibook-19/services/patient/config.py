# Database Configuration
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": "123456",
    "database": "clinic_system"
}

# Team Configuration
TEAM_NUMBER = 19
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)

# Appointment Service Configuration
SERVICE_PORT = 5004

SERVICE_URLS = {
    "doctor": "http://localhost:5002",
    "billing": "http://localhost:5003",
    "appointment": "http://localhost:5001",
    "notification": "http://localhost:5005",
}
CALL_TIMEOUT = 3  # seconds, used with requests.get/put/post(..., timeout=CALL_TIMEOUT)