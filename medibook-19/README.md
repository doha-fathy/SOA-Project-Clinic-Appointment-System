# MediBook-19 | Clinic Appointment System

## About the Project
MediBook-9 is a clinic appointment system built using a Service-Oriented Architecture (SOA). It separates the system into independent services to manage clinic operations, such as doctors, schedules, and appointments.

## Team Members & Responsibilities

| Team Member                | University ID | Responsibility / Service  |
|----------------------------|---------------|---------------------------|
| Doha Fathy Refaey Khodary  | 20230197      | Doctor & Schedule Service |
| Raneem Tamer Ahmed         | 20230139      | Billing Service           |
| Mariam Abdelrahman Youssef | 20230394      | Appointment Service       |
| Hamdy Mohamed Hamdy        | 20230126      | Patient Service           |
| Abdulla Ahmed Abdulla      | 20230224      | Notification Service      |
| Malak Hussein Mohammed     | 20230415      | JSP                        |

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
