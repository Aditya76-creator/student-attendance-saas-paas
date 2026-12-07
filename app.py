
import os
from datetime import date, datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "change-this-secret-before-deployment"
)

# Database configuration
db_url = os.environ.get("DATABASE_URL", "sqlite:///attendance.db")

if db_url.startswith("postgres://"):
    db_url = db_url.replace(
        "postgres://",
        "postgresql+psycopg://",
        1
    )
elif db_url.startswith("postgresql://"):
    db_url = db_url.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    )

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# User model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    class_name = db.Column(db.String(50), default="MTech CS")


# Attendance model
class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )
    attendance_date = db.Column(
        db.Date,
        nullable=False,
        default=date.today
    )
    status = db.Column(db.String(10), nullable=False)
    marked_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    student = db.relationship(
        "User",
        foreign_keys=[student_id]
    )


# Login required decorator
def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)

    return wrapped


# Role required decorator
def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if session.get("role") not in roles:
                flash(
                    "You do not have permission to access that page.",
                    "danger"
                )
                return redirect(url_for("dashboard"))

            return fn(*args, **kwargs)

        return wrapped

    return decorator


# Current logged-in user
@app.context_processor
def inject_user():
    user_id = session.get("user_id")

    return {
        "current_user": db.session.get(User, user_id)
        if user_id else None
    }


# Home page
@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session.clear()
            session.update(
                user_id=user.id,
                name=user.name,
                role=user.role
            )

            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# Dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    role = session["role"]

    if role == "student":
        records = Attendance.query.filter_by(
            student_id=session["user_id"]
        ).order_by(
            Attendance.attendance_date.desc()
        ).all()

        total = len(records)
        present = sum(
            record.status == "Present"
            for record in records
        )

        percent = round(
            present * 100 / total, 1
        ) if total else 0

        return render_template(
            "student_dashboard.html",
            records=records,
            total=total,
            present=present,
            percent=percent
        )

    students = User.query.filter_by(
        role="student"
    ).order_by(User.name).all()

    today = date.today()

    todays = Attendance.query.filter_by(
        attendance_date=today
    ).all()

    present = sum(
        record.status == "Present"
        for record in todays
    )

    absent = sum(
        record.status == "Absent"
        for record in todays
    )

    return render_template(
        "dashboard.html",
        students=students,
        present=present,
        absent=absent,
        today=today
    )


# Manage students
@app.route("/students", methods=["GET", "POST"])
@login_required
@role_required("admin")
def students():
    if request.method == "POST":
        username = request.form["username"].strip()

        if User.query.filter_by(username=username).first():
            flash("That username already exists.", "danger")
        else:
            user = User(
                name=request.form["name"].strip(),
                username=username,
                password=generate_password_hash(
                    request.form["password"]
                ),
                role="student",
                class_name=request.form.get(
                    "class_name",
                    "MTech CS"
                )
            )

            db.session.add(user)
            db.session.commit()

            flash("Student account created.", "success")

        return redirect(url_for("students"))

    students_list = User.query.filter_by(
        role="student"
    ).order_by(User.name).all()

    return render_template(
        "students.html",
        students=students_list
    )


# Attendance management
@app.route("/attendance", methods=["GET", "POST"])
@login_required
@role_required("admin", "teacher")
def attendance():
    selected = request.values.get(
        "date",
        date.today().isoformat()
    )

    try:
        day = datetime.strptime(
            selected,
            "%Y-%m-%d"
        ).date()
    except ValueError:
        day = date.today()

    students_list = User.query.filter_by(
        role="student"
    ).order_by(User.name).all()

    if request.method == "POST":
        for student in students_list:
            status = request.form.get(
                f"student_{student.id}"
            )

            if status in ("Present", "Absent"):
                record = Attendance.query.filter_by(
                    student_id=student.id,
                    attendance_date=day
                ).first()

                if record:
                    record.status = status
                    record.marked_by = session["user_id"]
                else:
                    db.session.add(
                        Attendance(
                            student_id=student.id,
                            attendance_date=day,
                            status=status,
                            marked_by=session["user_id"]
                        )
                    )

        db.session.commit()

        flash(
            f"Attendance saved for {day.strftime('%d %b %Y')}.",
            "success"
        )

        return redirect(
            url_for("attendance", date=day.isoformat())
        )

    existing = {
        record.student_id: record.status
        for record in Attendance.query.filter_by(
            attendance_date=day
        ).all()
    }

    return render_template(
        "attendance.html",
        students=students_list,
        day=day,
        existing=existing
    )


# Attendance reports
@app.route("/reports")
@login_required
@role_required("admin", "teacher")
def reports():
    rows = Attendance.query.join(
        User,
        Attendance.student_id == User.id
    ).order_by(
        Attendance.attendance_date.desc(),
        User.name
    ).all()

    return render_template(
        "reports.html",
        rows=rows
    )


# Database initialization and demo account creation
with app.app_context():
    db.create_all()

    admin_password = os.environ.get("ADMIN_PASSWORD")
    teacher_password = os.environ.get("TEACHER_PASSWORD")
    student_password = os.environ.get("STUDENT_PASSWORD")

    if (
        not User.query.filter_by(username="admin").first()
        and admin_password
        and teacher_password
        and student_password
    ):
        db.session.add_all([
            User(
                name="System Administrator",
                username="admin",
                password=generate_password_hash(admin_password),
                role="admin"
            ),
            User(
                name="Demo Teacher",
                username="teacher",
                password=generate_password_hash(teacher_password),
                role="teacher"
            ),
            User(
                name="Aarav Student",
                username="student1",
                password=generate_password_hash(student_password),
                role="student"
            ),
            User(
                name="Diya Student",
                username="student2",
                password=generate_password_hash(student_password),
                role="student"
            ),
            User(
                name="Kabir Student",
                username="student3",
                password=generate_password_hash(student_password),
                role="student"
            )
        ])

        db.session.commit()


# Run application locally
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
