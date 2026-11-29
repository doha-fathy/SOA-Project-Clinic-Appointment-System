# MediBook-19 | Clinic Appointment System

## About the Project
MediBook-9 is a clinic appointment system built using a Service-Oriented Architecture (SOA). It separates the system into independent services to manage clinic operations, such as doctors, schedules, and appointments.

## Team Members & Responsibilities

| Team Member | University ID | Responsibility / Service |
|---|---|---|
| Doha Fathy Refaey Khodary | 20230197 | Doctor & Schedule Service |
| [Member 2] | [ID] | [Service / responsibility] |
| [Member 3] | [ID] | [Service / responsibility] |
| [Member 4] | [ID] | [Service / responsibility] |
| [Member 5] | [ID] | [Service / responsibility] |

## Services Overview

| Service | Main Responsibility |
|---|---|
| Doctor & Schedule Service | Manages doctors and their available appointment slots. |
| Appointment Service | Handles appointment booking and related operations. |
| [Service Name] | [Short responsibility] |
| [Service Name] | [Short responsibility] |

## Technologies
- Python
- Flask
- MySQL
- REST APIs
- Postman
- Git & GitHub

## Project Structure

```text
services/
appointment/   app.py  config.py  requirements.txt
doctor/        
...
billing/       
patient/       
...
...
notification/  ...
webapp/                   
the JSP/Servlet project
postman/
medibook-T.postman_collection.json   one request per endpoint, error 
cases included
```

## Run the Appointment Service

```bash
cd services/appointment
pip install -r requirements.txt
python app.py
```

Make sure MySQL is running and the database settings in `config.py` are configured correctly.

---
*This project is developed as an academic team project.*
