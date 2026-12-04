

from flask import Flask, render_template, request, redirect, url_for
from pathlib import Path
import sqlite3

app = Flask(__name__)

DATABASE = Path(__file__).resolve().with_name("smartstudy.db")


# DATABASE CONNECTION
def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


# CREATE DATABASE AND TABLES
def init_db():
    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS timetable (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            duration REAL NOT NULL,
            task TEXT NOT NULL,
            completed INTEGER DEFAULT 0
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS progress (
            subject TEXT PRIMARY KEY,
            percentage INTEGER NOT NULL
        )
    """)

    connection.commit()
    connection.close()


# CREATE TABLES WHEN APP STARTS
init_db()


# HOME PAGE
@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        action = request.form.get("action")
        connection = get_db_connection()

        # ADD SUBJECT
        if action == "subject":

            subject = request.form.get("subject", "").strip()

            if subject:
                connection.execute(
                    "INSERT OR IGNORE INTO subjects (name) VALUES (?)",
                    (subject,)
                )

        # ADD TIMETABLE TASK
        elif action == "timetable":

            subject = request.form.get("subject")
            duration = request.form.get("duration", type=float)
            task = request.form.get("task", "").strip()

            subject_exists = connection.execute(
                "SELECT name FROM subjects WHERE name = ?",
                (subject,)
            ).fetchone()

            if subject_exists and duration is not None and 0 < duration <= 12 and task:
                connection.execute("""
                    INSERT INTO timetable
                    (subject, duration, task, completed)
                    VALUES (?, ?, ?, 0)
                """, (subject, duration, task))

        # UPDATE PROGRESS
        elif action == "progress":

            subject = request.form.get("subject")
            percentage = request.form.get("percentage", type=int)

            subject_exists = connection.execute(
                "SELECT name FROM subjects WHERE name = ?",
                (subject,)
            ).fetchone()

            if subject_exists and percentage is not None:
                if 0 <= percentage <= 100:
                    connection.execute("""
                        INSERT INTO progress (subject, percentage)
                        VALUES (?, ?)
                        ON CONFLICT(subject)
                        DO UPDATE SET percentage = excluded.percentage
                    """, (subject, percentage))

        # MARK TASK COMPLETED
        elif action == "complete":

            task_id = request.form.get("task_id", type=int)

            if task_id is not None:
                connection.execute(
                    "UPDATE timetable SET completed = 1 WHERE id = ?",
                    (task_id,)
                )

        # DELETE TASK
        elif action == "delete_task":

            task_id = request.form.get("task_id", type=int)

            if task_id is not None:
                connection.execute(
                    "DELETE FROM timetable WHERE id = ?",
                    (task_id,)
                )

        connection.commit()
        connection.close()

        return redirect(url_for("home"))

    # LOAD DATABASE INFORMATION
    connection = get_db_connection()

    subjects = [
        row["name"]
        for row in connection.execute(
            "SELECT name FROM subjects ORDER BY id"
        ).fetchall()
    ]

    timetable = [
        dict(row)
        for row in connection.execute(
            "SELECT * FROM timetable ORDER BY id"
        ).fetchall()
    ]

    progress = [
        dict(row)
        for row in connection.execute("""
            SELECT subjects.name AS subject,
                   COALESCE(progress.percentage, 0) AS percentage
            FROM subjects
            LEFT JOIN progress ON progress.subject = subjects.name
            ORDER BY subjects.id
        """).fetchall()
    ]

    connection.close()

    # SMART RECOMMENDATIONS AND STUDY PLAN
    recommendations = []
    study_plan = []

    for item in progress:
        subject = item["subject"]
        percentage = item["percentage"]

        if percentage < 40:
            message = "Revise the basics"
            plan = {
                "hours": 2,
                "focus": "Learn basic concepts and practice questions",
                "priority": "High",
            }

        elif percentage < 70:
            message = "Practice more questions"
            plan = {
                "hours": 1.5,
                "focus": "Solve practice questions and revise concepts",
                "priority": "Medium",
            }

        elif percentage < 100:
            message = "Try revision and mock tests"
            plan = {
                "hours": 1,
                "focus": "Revise important topics and attempt a mock test",
                "priority": "Low",
            }

        else:
            message = "Excellent! Move to the next topic"
            plan = {
                "hours": 0.5,
                "focus": "Quick revision and mixed practice",
                "priority": "Low",
            }

        recommendations.append({
            "subject": subject,
            "message": message,
            "hours": plan["hours"],
            "priority": plan["priority"],
        })
        study_plan.append({"subject": subject, **plan})

    # DAILY SUMMARY
    total_tasks = len(timetable)

    completed_tasks = sum(
        1 for item in timetable if item["completed"]
    )

    pending_tasks = total_tasks - completed_tasks

    # DISPLAY DASHBOARD
    return render_template(
        "index.html",
        subjects=subjects,
        timetable=timetable,
        progress=progress,
        recommendations=recommendations,
        study_plan=study_plan,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks
    )


if __name__ == "__main__":
    app.run(debug=True)
