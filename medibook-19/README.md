MediBook-19 | Clinic Appointment SystemGitHub Repository: https://github.com/doha-fathy/SOA-Project-Clinic-Appointment-SystemAbout the ProjectMediBook-19 is a clinic appointment system built using a Service-Oriented Architecture (SOA). It separates the system into five independent RESTful microservices alongside a JSP/Servlet web frontend to manage doctors, schedules, patients, billing, appointments, and notifications.Team Members & Responsibilities (Team 19)Team MemberUniversity IDResponsibility / ServiceDoha Fathy Refaey Khodary20230197Doctor & Schedule ServiceRaneem Tamer Ahmed20230139Billing ServiceMariam Abdelrahman Youssef20230394Appointment ServiceHamdy Mohamed Hamdy20230126Patient ServiceAbdulla Ahmed Abdulla20230224Notification ServiceMalak Hussein Mohammed20230415JSP Web ApplicationTechnologiesPython 3 & FlaskMySQLJava (JSP / Servlets) & Apache Tomcat 10REST APIs (JSON)PostmanGit & GitHubProject Structuremedibook-19/
├── README.md
├── database/
│   ├── schema.sql
│   └── sample_data.sql
├── services/
│   ├── appointment/    (port 5001) -> app.py, config.py, requirements.txt
│   ├── doctor/         (port 5002) -> app.py, config.py, requirements.txt
│   ├── billing/        (port 5003) -> app.py, config.py, requirements.txt
│   ├── patient/        (port 5004) -> app.py, config.py, requirements.txt
│   └── notification/   (port 5005) -> app.py, config.py, requirements.txt
├── webapp/             (JSP/Servlet frontend project)
└── postman/
    └── medibook-19.postman_collection.json
How to Run1. Database Setup (MySQL)Ensure MySQL Server is running.Execute database/schema.sql to create the database and tables.Execute database/sample_data.sql to populate initial doctors, slots, insurance plans, and sample records.Verify database credentials in config.py inside each service directory.2. Run the MicroservicesOpen a separate terminal for each service and run:# Appointment Service (Port 5001)
cd services/appointment
pip install -r requirements.txt
python app.py

# Doctor & Schedule Service (Port 5002)
cd services/doctor
pip install -r requirements.txt
python app.py

# Billing Service (Port 5003)
cd services/billing
pip install -r requirements.txt
python app.py

# Patient Service (Port 5004)
cd services/patient
pip install -r requirements.txt
python app.py

# Notification Service (Port 5005)
cd services/notification
pip install -r requirements.txt
python app.py
3. Run the Frontend (JSP / Tomcat)Open the webapp/ folder in IntelliJ IDEA (or your Java IDE).Configure Apache Tomcat 10 with Context Path /webapp on port 8080.Start the server and open http://localhost:8080/webapp/ in your browser.Testing with PostmanImport postman/medibook-19.postman_collection.json into Postman to test all endpoints and standardized error responses (400, 401, 404, 405, 409, 503) across all five services.
