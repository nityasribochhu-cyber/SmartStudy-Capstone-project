
-- =====================================
-- SMARTSTUDY DATABASE
-- Personal Adaptive Study Planner
-- =====================================

-- 1. SUBJECTS TABLE
CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

-- 2. TIMETABLE TABLE
CREATE TABLE IF NOT EXISTS timetable (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    duration REAL NOT NULL,
    task TEXT NOT NULL,
    completed INTEGER DEFAULT 0
);

-- 3. PROGRESS TABLE
CREATE TABLE IF NOT EXISTS progress (
    subject TEXT PRIMARY KEY,
    percentage INTEGER NOT NULL
);

-- 4. DISPLAY SUBJECTS
SELECT * FROM subjects;

-- 5. DISPLAY TIMETABLE
SELECT * FROM timetable;

-- 6. DISPLAY PROGRESS
SELECT * FROM progress;

-- 7. DISPLAY PENDING TASKS
SELECT * FROM timetable
WHERE completed = 0;

-- 8. DISPLAY COMPLETED TASKS
SELECT * FROM timetable
WHERE completed = 1;

-- 9. COUNT TOTAL TASKS
SELECT COUNT(*) FROM timetable;

-- 10. FIND LOW-PROGRESS SUBJECTS
SELECT * FROM progress
WHERE percentage < 40;

-- 11. FIND HIGH-PROGRESS SUBJECTS
SELECT * FROM progress
WHERE percentage >= 70;
