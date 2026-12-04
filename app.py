
import os
import time
import httpx

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from dotenv import load_dotenv
from functools import wraps

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 24 * 7

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("Supabase URL or key is missing from .env")


# ----------------------------------
# SUPABASE CONNECTION
# ----------------------------------

def auth_headers(token=None):
    headers = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json"
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"
    else:
        headers["Authorization"] = f"Bearer {SUPABASE_KEY}"

    return headers


def auth_request(endpoint, data=None, token=None):
    response = httpx.post(
        f"{SUPABASE_URL}/auth/v1/{endpoint}",
        headers=auth_headers(token),
        json=data or {},
        timeout=20
    )

    if response.status_code >= 400:
        try:
            error = response.json()
            message = error.get("msg") or error.get("message") or str(error)
        except Exception:
            message = "Authentication failed."

        raise ValueError(message)

    return response.json() if response.content else {}


def database_request(method, table, token, params=None, data=None,
                     prefer=None):
    headers = auth_headers(token)

    if prefer:
        headers["Prefer"] = prefer

    response = httpx.request(
        method,
        f"{SUPABASE_URL}/rest/v1/{table}",
        headers=headers,
        params=params,
        json=data,
        timeout=20
    )

    if response.status_code >= 400:
        try:
            error = response.json()
            message = error.get("message", str(error))
        except Exception:
            message = "Database request failed."

        raise ValueError(message)

    if response.content:
        return response.json()

    return []


# ----------------------------------
# USER SESSION
# ----------------------------------

def save_user_session(auth_data):
    user = auth_data.get("user") or {}
    # Registration may return no session until email confirmation
    auth_session = auth_data.get("session") or auth_data
    access_token = auth_session.get("access_token")
    refresh_token = auth_session.get("refresh_token")
    if not access_token or not refresh_token:
        return False
    session.clear()
    session.permanent = True
    session["access_token"] = access_token
    session["refresh_token"] = refresh_token
    session["user_id"] = user.get("id")
    session["email"] = user.get("email")
    session["expires_at"] = time.time() + auth_session.get(
        "expires_in", 3600
    )
    return True


def refresh_user_session():
    if not session.get("access_token"):
        return False

    expires_at = session.get("expires_at", 0)

    if time.time() < expires_at - 60:
        return True

    refresh_token = session.get("refresh_token")

    if not refresh_token:
        session.clear()
        return False

    try:
        data = auth_request(
            "token?grant_type=refresh_token",
            {"refresh_token": refresh_token}
        )

        if not save_user_session(data):
            session.clear()
            return False

        return True

    except Exception:
        session.clear()
        return False


@app.before_request
def check_login():
    public_pages = ["login", "register", "logout", "static"]

    if request.endpoint in public_pages:
        return

    if not session.get("access_token"):
        return redirect(url_for("login"))

    if not refresh_user_session():
        flash("Your session expired. Please login again.")
        return redirect(url_for("login"))


# ----------------------------------
# LOGIN
# ----------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if session.get("access_token"):
        return redirect(url_for("home"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        try:
            data = auth_request(
                "token?grant_type=password",
                {
                    "email": email,
                    "password": password
                }
            )

            if save_user_session(data):
                flash("Login successful!")
                return redirect(url_for("home"))

            flash("Login could not be completed. Please try again.")

        except Exception as error:
            flash(str(error))

    return render_template("login.html")


# ----------------------------------
# REGISTRATION
# ----------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if session.get("access_token"):
        return redirect(url_for("home"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if len(password) < 6:
            flash("Password must contain at least 6 characters.")
            return render_template("register.html")

        try:
            data = auth_request(
                "signup",
                {
                    "email": email,
                    "password": password
                }
            )

            if save_user_session(data):
                flash("Account created successfully!")
                return redirect(url_for("home"))

            flash(
                "Registration successful. Check your email to confirm "
                "your account, then login."
            )
            return redirect(url_for("login"))

        except Exception as error:
            flash(str(error))

    return render_template("register.html")


# ----------------------------------
# LOGOUT
# ----------------------------------

@app.route("/logout", methods=["GET", "POST"])
def logout():

    token = session.get("access_token")

    if token:
        try:
            auth_request("logout", token=token)
        except Exception:
            pass

    session.clear()
    flash("You have been logged out.")

    return redirect(url_for("login"))


# ----------------------------------
# DASHBOARD
# ----------------------------------

@app.route("/", methods=["GET", "POST"])
def home():

    token = session["access_token"]
    user_id = session["user_id"]

    # Handle dashboard forms
    if request.method == "POST":

        action = request.form.get("action")

        try:

            if action == "subject":

                subject_name = (
                    request.form.get("subject")
                    or request.form.get("subject_name")
                    or ""
                ).strip()

                if subject_name:
                    database_request(
                        "POST",
                        "subjects",
                        token,
                        data={
                            "user_id": user_id,
                            "name": subject_name
                        },
                        prefer="return=minimal"
                    )

            elif action == "timetable":

                subject = request.form.get("subject", "").strip()
                task = request.form.get("task", "").strip()
                duration = float(request.form.get("duration", 0))

                if not subject or not task or duration <= 0:
                    raise ValueError(
                        "Enter a subject, task and valid duration."
                    )

                database_request(
                    "POST",
                    "timetable",
                    token,
                    data={
                        "user_id": user_id,
                        "subject": subject,
                        "duration": duration,
                        "task": task,
                        "completed": False
                    },
                    prefer="return=minimal"
                )

            elif action == "progress":

                subject = request.form.get("subject", "").strip()
                percentage = int(request.form.get("percentage", 0))

                if not subject or not 0 <= percentage <= 100:
                    raise ValueError(
                        "Progress must be between 0 and 100."
                    )

                database_request(
                    "POST",
                    "progress",
                    token,
                    params={"on_conflict": "user_id,subject"},
                    data={
                        "user_id": user_id,
                        "subject": subject,
                        "percentage": percentage
                    },
                    prefer="resolution=merge-duplicates,return=minimal"
                )

            elif action == "complete":

                task_id = (
                    request.form.get("task_id")
                    or request.form.get("id")
                )

                if task_id:
                    database_request(
                        "PATCH",
                        "timetable",
                        token,
                        params={
                            "id": f"eq.{task_id}",
                            "user_id": f"eq.{user_id}"
                        },
                        data={"completed": True},
                        prefer="return=minimal"
                    )

            elif action == "delete_task":

                task_id = (
                    request.form.get("task_id")
                    or request.form.get("id")
                )

                if task_id:
                    database_request(
                        "DELETE",
                        "timetable",
                        token,
                        params={
                            "id": f"eq.{task_id}",
                            "user_id": f"eq.{user_id}"
                        },
                        prefer="return=minimal"
                    )

        except Exception as error:
            flash(f"Could not complete the action: {error}")

        return redirect(url_for("home"))

    # ----------------------------------
    # GET DATA FROM SUPABASE
    # ----------------------------------

    try:

        subject_rows = database_request(
            "GET",
            "subjects",
            token,
            params={
                "select": "id,name",
                "user_id": f"eq.{user_id}",
                "order": "id.asc"
            }
        )

        timetable_rows = database_request(
            "GET",
            "timetable",
            token,
            params={
                "select": "id,subject,duration,task,completed",
                "user_id": f"eq.{user_id}",
                "order": "id.desc"
            }
        )

        progress_rows = database_request(
            "GET",
            "progress",
            token,
            params={
                "select": "id,subject,percentage",
                "user_id": f"eq.{user_id}",
                "order": "id.asc"
            }
        )

        # Create progress entries for subjects that do not have one
        existing_progress_subjects = {
            row["subject"] for row in progress_rows
        }
        for subject_row in subject_rows:
            subject_name = subject_row["name"]
            if subject_name not in existing_progress_subjects:
                database_request(
                    "POST",
                    "progress",
                    token,
                    data={
                        "user_id": user_id,
                        "subject": subject_name,
                        "percentage": 0
                    },
                    prefer="return=minimal"
                )

        # Fetch progress again after creating missing entries
        progress_rows = database_request(
            "GET",
            "progress",
            token,
            params={
                "select": "id,subject,percentage",
                "user_id": f"eq.{user_id}",
                "order": "id.asc"
            }
        )

    except Exception as error:
        flash(f"Could not load dashboard data: {error}")
        subject_rows = []
        timetable_rows = []
        progress_rows = []

    subjects = [row["name"] for row in subject_rows]

    timetable = [
        {
            "id": row["id"],
            "subject": row["subject"],
            "duration": row["duration"],
            "task": row["task"],
            "completed": row["completed"]
        }
        for row in timetable_rows
    ]

    progress = [
        {
            "subject": row["subject"],
            "percentage": row["percentage"]
        }
        for row in progress_rows
    ]

    # ----------------------------------
    # DASHBOARD SUMMARY
    # ----------------------------------

    total_tasks = len(timetable)

    completed_tasks = sum(
        1 for task in timetable if task["completed"]
    )

    pending_tasks = total_tasks - completed_tasks

    total_hours = sum(
        float(task["duration"]) for task in timetable
    )

    overall_progress = (
        round(
            sum(item["percentage"] for item in progress)
            / len(progress)
        )
        if progress else 0
    )

    # ----------------------------------
    # STUDY RECOMMENDATIONS
    # ----------------------------------

    recommendations = []

    for item in progress:

        percentage = item["percentage"]

        if percentage < 40:
            recommendations.append({
                "subject": item["subject"],
                "message": "Revise the basic concepts and important topics.",
                "hours": 2,
                "priority": "High"
            })

        elif percentage < 70:
            recommendations.append({
                "subject": item["subject"],
                "message": "Practice exercises and solve previous questions.",
                "hours": 1.5,
                "priority": "Medium"
            })

        elif percentage < 100:
            recommendations.append({
                "subject": item["subject"],
                "message": "Revise important topics and take a mock test.",
                "hours": 1,
                "priority": "Low"
            })

        else:
            recommendations.append({
                "subject": item["subject"],
                "message": "Great progress! Continue with regular revision.",
                "hours": 0.5,
                "priority": "Low"
            })

    return render_template(
        "index.html",
        subjects=subjects,
        timetable=timetable,
        progress=progress,
        recommendations=recommendations,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        total_hours=round(total_hours, 2),
        overall_progress=overall_progress,
        email=session.get("email")
    )


# ----------------------------------
# RUN APPLICATION
# ----------------------------------

if __name__ == "__main__":
    app.run(debug=True)
