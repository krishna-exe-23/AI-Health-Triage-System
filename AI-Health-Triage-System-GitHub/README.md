# AI Health Triage: Doctor-Patient Smart Triage System

A Flask-based web application for patient symptom intake, rule-based triage prioritization, doctor management, appointment scheduling, notifications, and chatbot guidance.

## Features

- Admin and doctor login workflows
- Patient and doctor record management
- Rule-based symptom assessment and priority classification
- Red-flag symptom checks and doctor notifications
- Appointment booking and management
- Triage history
- Chatbot interface for symptom-entry guidance

## Technology Stack

- Python
- Flask
- MySQL
- HTML, CSS, JavaScript
- Jinja2 templates

## Project Structure

```text
AI-Health-Triage-System/
├── app.py
├── config.py
├── seed.py
├── requirements.txt
├── .env.example
├── .gitignore
├── static/
│   ├── css/
│   └── js/
└── templates/
```

## Prerequisites

- Python 3.10 or a compatible newer Python version
- MySQL Server
- pip

## Setup

1. Clone this repository:

   ```bash
   git clone <your-repository-url>
   cd AI-Health-Triage-System
   ```

2. Create and activate a virtual environment:

   **Windows PowerShell**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and enter your local MySQL username and password.

   The application reads database settings and its Flask secret key from environment variables. Do not commit `.env`.

5. Ensure MySQL is running and the configured MySQL user has permission to create the `ai_health_triage` database and its tables.

6. Start the application:

   ```bash
   python app.py
   ```

7. Open the local address shown in the terminal (normally `http://127.0.0.1:5000`).

The application initializes its database tables when started. `seed.py` is an optional sample-data script; run it only after the application has created the tables:

```bash
python seed.py
```

## Important Notes

- The triage engine in this project is rule-based. It is a decision-support aid, not a medical diagnosis system.
- The application is intended for academic demonstration and local development. Review authentication, password storage, authorization checks, and deployment settings before any real-world or public deployment.
- Use only fictional or anonymized patient data in demonstrations and repositories.
- Never commit database passwords, secret keys, real patient records, or your local `.env` file.

## Project Team

- Krishna R Bhajantri
- Medha Chitragar
- DM Niharika

## Academic Project

B.E. Final Year Project, 2026–2027  
Department of Information Science and Engineering  
Basaveshwar Engineering College, Bagalkot
