"""Reset the SQLite database with the Phase 3 test data.

Run before every test cycle so results are repeatable:
    python seed.py                 # uses instance/unireg.db
    python seed.py path/to/test.db # any other file
"""
import os
import sqlite3
import sys
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

DEFAULT_DB = os.environ.get("UNIREG_DB", os.path.join("instance", "unireg.db"))

SCHEMA = """
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS grades;
DROP TABLE IF EXISTS registrations;
DROP TABLE IF EXISTS settings;

CREATE TABLE students (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    password_hash   TEXT NOT NULL,
    cgpa            REAL,              -- NULL = new student, no CGPA yet
    need_based      INTEGER NOT NULL DEFAULT 0,
    sibling         INTEGER NOT NULL DEFAULT 0,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until    REAL,
    reg_days_late   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE courses (
    code         TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    credit_hours INTEGER NOT NULL,
    prerequisite TEXT,
    slot         TEXT NOT NULL,
    capacity     INTEGER NOT NULL DEFAULT 50,
    seats_taken  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE grades (               -- results from earlier semesters + admin entries
    student_id  TEXT NOT NULL,
    course_code TEXT NOT NULL,
    marks       REAL NOT NULL,
    semester    TEXT NOT NULL,
    PRIMARY KEY (student_id, course_code, semester)
);

CREATE TABLE registrations (        -- current semester
    student_id  TEXT NOT NULL,
    course_code TEXT NOT NULL,
    PRIMARY KEY (student_id, course_code)
);

CREATE TABLE settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

PASSWORD = "Pass1234"

# id, name, cgpa, need_based, sibling, purpose
STUDENTS = [
    ("FA23-BSE-001", "Ali Raza", 3.20, 0, 0),      # normal student, happy path
    ("FA23-BSE-002", "Sara Khan", 2.40, 0, 0),     # failed prerequisite (PF = F)
    ("FA23-BSE-003", "Usman Tariq", 1.80, 1, 0),   # probation, 15 CH limit
    ("FA23-BSE-004", "Ayesha Noor", 3.75, 1, 1),   # merit + sibling, hits 60% cap
    ("FA23-BSE-005", "Hamza Iqbal", 3.00, 0, 1),   # sibling only
    ("FA23-BSE-006", "Fatima Zahra", 3.10, 0, 0),  # lockout tests
    ("FA25-BSE-007", "Bilal Ahmed", None, 0, 0),   # new student, no results yet
]

# code, title, credit hours, prerequisite, slot, seats_taken
COURSES = [
    ("PF", "Programming Fundamentals", 3, None, "Mon-08", 30),
    ("OOP", "Object Oriented Programming", 3, "PF", "Mon-10", 30),
    ("DSA", "Data Structures and Algorithms", 4, "OOP", "Mon-12", 25),
    ("SE-301", "Software Project Management", 3, None, "Tue-08", 50),  # full 50/50
    ("MTH-101", "Calculus", 3, None, "Tue-10", 20),
    ("ENG-101", "Communication Skills", 3, None, "Tue-12", 20),
    ("PHY-101", "Applied Physics", 3, None, "Wed-08", 20),
    ("ISL-101", "Islamic Studies", 3, None, "Wed-10", 20),
    ("DB-201", "Database Systems", 3, None, "Wed-12", 20),
    ("SE-201", "Software Requirements Engineering", 3, None, "Thu-08", 20),
    ("SE-210", "Software Testing", 3, None, "Thu-10", 20),
    ("HCI-201", "Human Computer Interaction", 3, None, "Thu-12", 49),  # 1 seat left
    ("LAB-101", "Computing Lab", 2, None, "Fri-08", 20),
    ("SEM-100", "Seminar", 1, None, "Fri-10", 20),
    ("SE-220", "Software Quality Assurance", 3, None, "Thu-08", 20),  # clashes with SE-201
]

# student, course, marks, semester
GRADES = [
    ("FA23-BSE-001", "PF", 78, "Fall 2023"),
    ("FA23-BSE-001", "OOP", 72, "Spring 2024"),
    ("FA23-BSE-002", "PF", 40, "Fall 2023"),        # F -> OOP blocked
    ("FA23-BSE-004", "PF", 92, "Fall 2023"),
    ("FA23-BSE-004", "OOP", 88, "Spring 2024"),
    ("FA23-BSE-005", "PF", 70, "Fall 2023"),
    ("FA23-BSE-006", "PF", 74, "Fall 2023"),
]


def seed(db_path=DEFAULT_DB, today=None):
    today = today or date.today()
    folder = os.path.dirname(db_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    pw_hash = generate_password_hash(PASSWORD)
    conn.executemany(
        "INSERT INTO students (id, name, password_hash, cgpa, need_based, sibling) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        [(sid, name, pw_hash, cgpa, need, sib) for sid, name, cgpa, need, sib in STUDENTS],
    )
    conn.executemany(
        "INSERT INTO courses (code, title, credit_hours, prerequisite, slot, seats_taken) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        COURSES,
    )
    conn.executemany(
        "INSERT INTO grades (student_id, course_code, marks, semester) VALUES (?, ?, ?, ?)",
        GRADES,
    )
    # Registration window: open from 7 days ago until 7 days from today
    conn.executemany(
        "INSERT INTO settings (key, value) VALUES (?, ?)",
        [("reg_start", (today - timedelta(days=7)).isoformat()),
         ("reg_end", (today + timedelta(days=7)).isoformat())],
    )
    conn.commit()
    conn.close()
    return db_path


if __name__ == "__main__":
    path = seed(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DB)
    print(f"Database reset with test data: {path}")
    print(f"All students use password {PASSWORD}; admin login is admin / Admin1234")
