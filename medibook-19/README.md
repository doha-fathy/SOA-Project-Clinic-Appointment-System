# MediBook-19 | Clinic Appointment System

**GitHub Repository:** [SOA-Project-Clinic-Appointment-System](https://github.com/doha-fathy/SOA-Project-Clinic-Appointment-System)

## About the Project

MediBook-19 is a clinic appointment system built using **Service-Oriented Architecture (SOA)**.

The system consists of five independent RESTful microservices and a JSP/Servlet web application. It manages doctors, schedules, patients, billing, appointments, and notifications.

## Team Members & Responsibilities

| Team Member                | University ID | Responsibility            |
| -------------------------- | ------------- | ------------------------- |
| Doha Fathy Refaey Khodary  | 20230197      | Doctor & Schedule Service |
| Raneem Tamer Ahmed         | 20230139      | Billing Service           |
| Mariam Abdelrahman Youssef | 20230394      | Appointment Service       |
| Hamdy Mohamed Hamdy        | 20230126      | Patient Service           |
| Abdulla Ahmed Abdulla      | 20230224      | Notification Service      |
| Malak Hussein Mohammed     | 20230415      | JSP Web Application       |

## Technologies Used

- Python 3 & Flask
- MySQL
- `mysql-connector-python` with direct SQL queries (raw SQL) for database access
- Java (JSP / Servlets)
- Apache Tomcat 10
- REST APIs (JSON)
- Postman
- Git & GitHub

## Project Structure

```text
medibook-19/
│
├── README.md
│
├── database/
│   ├── schema.sql
│   └── sample_data.sql
│
├── services/
│   ├── appointment/       (Port 5001)
│   │   ├── app.py
│   │   ├── config.py
│   │   └── requirements.txt
│   │
│   ├── doctor/            (Port 5002)
│   │   ├── app.py
│   │   ├── config.py
│   │   └── requirements.txt
│   │
│   ├── Billing/           (Port 5003)
│   │   ├── app.py
│   │   ├── config.py
│   │   └── requirements.txt
│   │
│   ├── patient/           (Port 5004)
│   │   ├── app.py
│   │   ├── config.py
│   │   └── requirements.txt
│   │
│   └── notification/      (Port 5005)
│       ├── app.py
│       ├── config.py
│       └── requirements.txt
│
├── webapp/
│   └── JSP / Servlet frontend
│
└── postman/
    └── medibook-19.postman_collection.json
```

## How to Run

### 1. Database Setup (MySQL)

1. Make sure the MySQL Server is running.
2. Execute `database/schema.sql` to create the database and tables.
3. Execute `database/sample_data.sql` to insert the initial sample data.
4. Check the database credentials in the `config.py` file inside each service directory.

### 2. Run the Microservices

Each microservice runs independently on its own port.

Open a separate terminal for each service.

**Appointment Service (Port 5001)**

```bash
cd services/appointment
pip install -r requirements.txt
python app.py
```

**Doctor & Schedule Service (Port 5002)**

```bash
cd services/doctor
pip install -r requirements.txt
python app.py
```

**Billing Service (Port 5003)**

```bash
cd services/Billing
pip install -r requirements.txt
python app.py
```

**Patient Service (Port 5004)**

```bash
cd services/patient
pip install -r requirements.txt
python app.py
```

**Notification Service (Port 5005)**

```bash
cd services/notification
pip install -r requirements.txt
python app.py
```

### 3. Run the Frontend (JSP / Tomcat)

1. Open the `webapp/` folder in IntelliJ IDEA or your preferred Java IDE.
2. Configure Apache Tomcat 10.
3. Set the Context Path to `/webapp` and the server port to `8080`.
4. Start the Tomcat server.
5. Open the application in your browser:

```text
http://localhost:8080/webapp/
```

## Testing with Postman

1. Open Postman.
2. Import the collection:

```text
postman/medibook-19.postman_collection.json
```

3. Use the collection to test the REST API endpoints across all five microservices.

The services use standardized error responses for different HTTP status codes, including:

- `400` – Bad Request
- `401` – Unauthorized
- `404` – Not Found
- `405` – Method Not Allowed
- `409` – Conflict
- `503` – Service Unavailable
