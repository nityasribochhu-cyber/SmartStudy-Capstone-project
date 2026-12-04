
-- =========================================
-- SMARTSTUDY DATABASE
-- Personal Adaptive Study Planner
-- SQLite Database
-- =========================================


-- TABLE 1: SUBJECTS

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);


-- TABLE 2: TIMETABLE

CREATE TABLE IF NOT EXISTS timetable (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    duration REAL NOT NULL,
    task TEXT NOT NULL,
    completed INTEGER DEFAULT 0
);


-- TABLE 3: PROGRESS

CREATE TABLE IF NOT EXISTS progress (
    subject TEXT PRIMARY KEY,
    percentage INTEGER NOT NULL
);


-- =========================================
-- USEFUL SQL QUERIES
-- =========================================

-- Display all subjects
SELECT * FROM subjects;


-- Display all timetable tasks
SELECT * FROM timetable;


-- Display all progress
SELECT * FROM progress;


-- Display pending tasks
SELECT * FROM timetable
WHERE completed = 0;


-- Display completed tasks
SELECT * FROM timetable
WHERE completed = 1;


-- Count total tasks
SELECT COUNT(*) AS total_tasks
FROM timetable;


-- Count completed tasks
SELECT COUNT(*) AS completed_tasks
FROM timetable
WHERE completed = 1;


-- Count pending tasks
SELECT COUNT(*) AS pending_tasks
FROM timetable
WHERE completed = 0;


-- Find subjects with low progress
SELECT *
FROM progress
WHERE percentage < 40;


-- Find subjects with high progress
SELECT *
FROM progress
WHERE percentage >= 70;


-- Update Python progress example
-- UPDATE progress
-- SET percentage = 50
-- WHERE subject = 'Python';


-- Mark a task completed example
-- UPDATE timetable
-- SET completed = 1
-- WHERE id = 1;


-- Delete a task example
-- DELETE FROM timetable
-- WHERE id = 1;


-- =========================================
-- END OF SMARTSTUDY DATABASE
-- =========================================

