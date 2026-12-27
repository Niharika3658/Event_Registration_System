# Event Registration System
Flask, SQLite, HTML, CSS and JavaScript campus event portal.
## Setup
python -m venv venv
Windows: venv\Scripts\activate
pip install -r requirements.txt
Copy .env.example to .env and change the secret and password before first run.
python -m backend.app
Open http://127.0.0.1:5000
Demo organizer username: admin. The password is set in your local .env file. Use fake participant data only.
API: GET /events, GET /events/1, POST /register, POST /organizer/login, GET /organizer/registrations?event_id=1, POST /organizer/logout.
Security: parameterized queries, hashed passwords, unique registration, transactional seat check, session authentication. Demo development server only; configure HTTPS, rate limiting and CSRF protection before public deployment.
