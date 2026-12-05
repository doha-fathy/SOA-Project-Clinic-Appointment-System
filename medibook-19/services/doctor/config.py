# Database Configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "clinic_user",
    "password": "123456",
    "database": "clinic_system",
    "port": 3306
}

# Team Configuration
T = 19
CLINIC_NAME = f"MediBook-{T}"
BOOKING_FEE = 20 + T
LOYALTY_THRESHOLD = 3 + (T % 3)

# Doctor Service Configuration
SERVICE_PORT = 5002