# AttendEase — Student Attendance Management System

A Flask + PostgreSQL web application demonstrating:
- **SaaS (Practical 9):** students and teachers access a ready-to-use attendance application in a browser.
- **PaaS (Practical 10):** application deployment and hosting on Render.

## Run locally
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Run `python -m venv venv`
4. Activate it: Windows PowerShell `venv\\Scripts\\Activate.ps1`
5. Run `pip install -r requirements.txt`
6. Run `python app.py`
7. Open http://127.0.0.1:5000

SQLite is used automatically for local testing. On Render, the supplied `render.yaml` creates a PostgreSQL database.

## Demo logins
- Admin: `admin` / `Admin@123`
- Teacher: `teacher` / `Teacher@123`
- Student: `student1` / `Student@123`

Change demo passwords and SECRET_KEY before using this with real student information. Demo accounts are for lab demonstration only.

## Deploy on Render (Blueprint)
1. Create a GitHub repository and upload all files in this folder.
2. Sign in to https://render.com and choose **New → Blueprint**.
3. Connect the GitHub repository containing `render.yaml`.
4. Review the web service and PostgreSQL database, then deploy.
5. Open the generated `onrender.com` URL and sign in with a demo account.
6. Verify admin student management, teacher attendance marking, student attendance view, and reports.

Render free services/databases may have usage limits or expire; check the current Render plan details before relying on persistent production data.
