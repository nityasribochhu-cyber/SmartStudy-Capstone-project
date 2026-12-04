# SmartStudy – Smart Study Planner

## Project Overview
SmartStudy is a full-stack web application designed to help students organize their studies, manage daily tasks, create timetables, and track their learning progress.

## Features
- User registration and login
- Secure session management
- Add and manage subjects
- Create and manage study timetables
- Track subject-wise study progress
- Mark tasks as completed
- Delete study tasks
- Store user data in an online Supabase PostgreSQL database
- Responsive dashboard interface

## Technologies Used
- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python Flask
- **Database:** Supabase PostgreSQL
- **Authentication:** Supabase Auth
- **Development Tool:** Visual Studio Code

## Project Structure
```text
study smart/
├── app.py
├── templates/
│   ├── index.html
│   ├── login.html
│   └── register.html
├── static/
│   └── style.css
├── database.sql
├── requirements.txt
└── README.md
```

## How to Run the Project

1. Install Python.
2. Install the required packages:

```bash
python -m pip install -r requirements.txt
```

3. Configure the Supabase URL and publishable key in your local `.env` file.
4. Start the application:

```bash
python app.py
```

5. Open `http://127.0.0.1:5000` in your browser.

## Database
Supabase PostgreSQL stores subjects, timetable tasks, and progress records. Supabase Auth manages user authentication.

## Project Objective
The objective of SmartStudy is to provide students with a simple platform to plan study activities, organize tasks, and monitor academic progress.