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

# Doctor Service Configuration
SERVICE_PORT = 5002