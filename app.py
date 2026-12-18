"""UniReg - Student Course Registration and Result Portal (system under test).

Routes call the pure functions in services/, so the business rules are tested
once in unit tests (white box) and again through the API and UI (black box).

Run:  python seed.py  then  flask --app app run
"""
import os
import sqlite3
import time
from datetime import date
from functools import wraps

from flask import (Flask, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash

from services import auth, fee, grading, registration

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("UNIREG_SECRET", "dev-only-change-me"),
        DATABASE=os.environ.get("UNIREG_DB", os.path.join(BASE_DIR, "instance", "unireg.db")),
        # BR-02 says 15 minutes. Tests set UNIREG_LOCK_SECONDS to a few seconds
        # so TC-AUTH-10 does not have to wait 15 real minutes.
        LOCK_SECONDS=int(os.environ.get("UNIREG_LOCK_SECONDS", auth.DEFAULT_LOCK_SECONDS)),
        ADMIN_ID="admin",
        ADMIN_PASSWORD="Admin1234",
    )
    if test_config:
        app.config.update(test_config)

    # ---------------------------------------------------------------- database
    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def get_setting(key):
        row = get_db().execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def current_window():
        start = date.fromisoformat(get_setting("reg_start"))
        end = date.fromisoformat(get_setting("reg_end"))
        return registration.window_status(start, end)

    def get_student(student_id):
        return get_db().execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()

    def past_grades(student_id):
        rows = get_db().execute(
            "SELECT course_code, marks FROM grades WHERE student_id = ?", (student_id,)
        ).fetchall()
        letters = {}
        for row in rows:
            letter, _ = grading.marks_to_grade(row["marks"])
            # keep the best attempt if a course was repeated
            if row["course_code"] not in letters or grading.is_passing(letter):
                letters[row["course_code"]] = letter
        return letters

    def registered_courses(student_id):
        return get_db().execute(
            "SELECT c.* FROM registrations r JOIN courses c ON c.code = r.course_code "
            "WHERE r.student_id = ? ORDER BY c.code", (student_id,)
        ).fetchall()

    # ------------------------------------------------------------- shared logic
    def do_login(student_id, password):
        """Returns (http_status, message). Used by both the page and the API."""
        if not auth.validate_student_id(student_id):
            return 400, "Invalid Student ID format"
        ok, msg = auth.validate_password(password)
        if not ok:
            return 400, msg
        student = get_student(student_id)
        if student is None:
            return 401, "Invalid Student ID or password"

        correct = check_password_hash(student["password_hash"], password)
        result, failed, locked_until = auth.check_login(
            student["failed_attempts"], student["locked_until"], correct,
            time.time(), app.config["LOCK_SECONDS"])
        db = get_db()
        db.execute("UPDATE students SET failed_attempts = ?, locked_until = ? WHERE id = ?",
                   (failed, locked_until, student_id))
        db.commit()

        if result == auth.OK:
            session.clear()
            session["student_id"] = student_id
            session["role"] = "student"
            return 200, f"Welcome, {student['name'].split()[0]}"
        if result in (auth.LOCKED, auth.LOCKED_NOW):
            return 423, f"Account locked. Try again in {lock_text(locked_until)}"
        left = auth.MAX_FAILED_ATTEMPTS - failed
        return 401, f"Invalid Student ID or password ({left} attempt(s) left)"

    def lock_text(locked_until):
        remaining = max(1, int(round(locked_until - time.time())))
        if remaining >= 60:
            minutes = (remaining + 59) // 60
            return f"{minutes} minutes"
        return f"{remaining} seconds"

    def do_register(student_id, codes):
        """Returns (http_status, message, total_ch)."""
        student = get_student(student_id)
        db = get_db()
        courses = []
        for code in codes:
            row = db.execute("SELECT * FROM courses WHERE code = ?", (code,)).fetchone()
            if row is None:
                return 400, f"Unknown course {code}", 0
            courses.append(dict(row))

        state, days_late = current_window()
        # A student re-submitting replaces their own registration, so their own
        # seats do not count against them.
        mine = {r["code"] for r in registered_courses(student_id)}
        for c in courses:
            if c["code"] in mine:
                c["seats_taken"] -= 1

        ok, msg = registration.can_register(courses, student["cgpa"],
                                            past_grades(student_id), state)
        if not ok:
            return 400, msg, 0

        total = sum(c["credit_hours"] for c in courses)
        for code in mine:
            db.execute("UPDATE courses SET seats_taken = seats_taken - 1 WHERE code = ?", (code,))
        db.execute("DELETE FROM registrations WHERE student_id = ?", (student_id,))
        for c in courses:
            db.execute("INSERT INTO registrations (student_id, course_code) VALUES (?, ?)",
                       (student_id, c["code"]))
            db.execute("UPDATE courses SET seats_taken = seats_taken + 1 WHERE code = ?",
                       (c["code"],))
        db.execute("UPDATE students SET reg_days_late = ? WHERE id = ?", (days_late, student_id))
        db.commit()
        message = f"Registered {len(courses)} courses ({total} credit hours)"
        if state == registration.LATE:
            message += f". Late fine Rs {fee.LATE_FINE:,} added"
        return 200, message, total

    def fee_for(student_id):
        student = get_student(student_id)
        total_ch = sum(c["credit_hours"] for c in registered_courses(student_id))
        if total_ch == 0:
            return None
        return fee.fee_breakdown(total_ch, student["cgpa"] or 0.0, bool(student["need_based"]),
                                 bool(student["sibling"]), student["reg_days_late"])

    def results_for(student_id):
        rows = get_db().execute(
            "SELECT g.course_code, g.marks, g.semester, c.title, c.credit_hours "
            "FROM grades g JOIN courses c ON c.code = g.course_code "
            "WHERE g.student_id = ? ORDER BY g.semester, g.course_code", (student_id,)
        ).fetchall()
        items = []
        for r in rows:
            letter, points = grading.marks_to_grade(r["marks"])
            items.append({"code": r["course_code"], "title": r["title"], "semester": r["semester"],
                          "marks": r["marks"], "credit_hours": r["credit_hours"],
                          "grade": letter, "points": points})
        gpa = grading.calculate_gpa([(i["marks"], i["credit_hours"]) for i in items])
        return items, gpa

    # -------------------------------------------------------------- decorators
    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != "student":
                if request.path.startswith("/api/"):
                    return jsonify(ok=False, error="Login required"), 401
                flash("Please log in first", "warning")
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != "admin":
                flash("Admin login required", "warning")
                return redirect(url_for("admin_login"))
            return view(*args, **kwargs)
        return wrapped

    # ------------------------------------------------------------------- pages
    @app.route("/")
    def index():
        return redirect(url_for("dashboard" if session.get("role") == "student" else "login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            status, msg = do_login(request.form.get("student_id", "").strip(),
                                   request.form.get("password", ""))
            if status == 200:
                flash(msg, "success")
                return redirect(url_for("dashboard"))
            flash(msg, "danger")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Logged out", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        sid = session["student_id"]
        student = get_student(sid)
        courses = registered_courses(sid)
        state, days_late = current_window()
        return render_template("dashboard.html", student=student, courses=courses,
                               total_ch=sum(c["credit_hours"] for c in courses),
                               window_state=state, days_late=days_late,
                               on_probation=grading.is_on_probation(student["cgpa"]))

    @app.route("/register", methods=["GET", "POST"])
    @login_required
    def register():
        sid = session["student_id"]
        if request.method == "POST":
            status, msg, _ = do_register(sid, request.form.getlist("courses"))
            flash(msg, "success" if status == 200 else "danger")
            if status == 200:
                return redirect(url_for("dashboard"))
        courses = get_db().execute("SELECT * FROM courses ORDER BY code").fetchall()
        mine = {c["code"] for c in registered_courses(sid)}
        selected = set(request.form.getlist("courses")) if request.method == "POST" else mine
        state, days_late = current_window()
        return render_template("register.html", courses=courses, selected=selected,
                               window_state=state, days_late=days_late,
                               start=get_setting("reg_start"), end=get_setting("reg_end"))

    @app.route("/fee")
    @login_required
    def fee_page():
        sid = session["student_id"]
        return render_template("fee.html", student=get_student(sid), challan=fee_for(sid),
                               courses=registered_courses(sid))

    @app.route("/results")
    @login_required
    def results():
        sid = session["student_id"]
        items, gpa = results_for(sid)
        return render_template("results.html", student=get_student(sid), items=items, gpa=gpa)

    # ------------------------------------------------------------------- admin
    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "POST":
            if (request.form.get("admin_id") == app.config["ADMIN_ID"]
                    and request.form.get("password") == app.config["ADMIN_PASSWORD"]):
                session.clear()
                session["role"] = "admin"
                flash("Welcome, Admin", "success")
                return redirect(url_for("admin"))
            flash("Invalid admin credentials", "danger")
        return render_template("admin_login.html")

    @app.route("/admin", methods=["GET", "POST"])
    @admin_required
    def admin():
        db = get_db()
        if request.method == "POST":
            action = request.form.get("action")
            if action == "add_course":
                msg, cat = admin_add_course(request.form)
            elif action == "set_window":
                msg, cat = admin_set_window(request.form)
            elif action == "enter_marks":
                msg, cat = admin_enter_marks(request.form)
            else:
                msg, cat = "Unknown action", "danger"
            flash(msg, cat)
            return redirect(url_for("admin"))
        courses = db.execute("SELECT * FROM courses ORDER BY code").fetchall()
        students = db.execute("SELECT id, name, cgpa FROM students ORDER BY id").fetchall()
        return render_template("admin.html", courses=courses, students=students,
                               start=get_setting("reg_start"), end=get_setting("reg_end"))

    def admin_add_course(form):
        code = form.get("code", "").strip().upper()
        title = form.get("title", "").strip()
        slot = form.get("slot", "").strip()
        prereq = form.get("prerequisite", "").strip().upper() or None
        try:
            ch = int(form.get("credit_hours", ""))
        except ValueError:
            return "Credit hours must be a whole number", "danger"
        if not code or not title or not slot or not (1 <= ch <= 4):
            return "Code, title, slot and credit hours (1-4) are required", "danger"
        db = get_db()
        if db.execute("SELECT 1 FROM courses WHERE code = ?", (code,)).fetchone():
            return f"Course {code} already exists", "danger"
        db.execute("INSERT INTO courses (code, title, credit_hours, prerequisite, slot) "
                   "VALUES (?, ?, ?, ?, ?)", (code, title, ch, prereq, slot))
        db.commit()
        return f"Course {code} added", "success"

    def admin_set_window(form):
        try:
            start = date.fromisoformat(form.get("reg_start", ""))
            end = date.fromisoformat(form.get("reg_end", ""))
        except ValueError:
            return "Dates must be in YYYY-MM-DD format", "danger"
        if end < start:
            return "End date must be on or after the start date", "danger"
        db = get_db()
        db.execute("UPDATE settings SET value = ? WHERE key = 'reg_start'", (start.isoformat(),))
        db.execute("UPDATE settings SET value = ? WHERE key = 'reg_end'", (end.isoformat(),))
        db.commit()
        return f"Registration window set to {start} - {end}", "success"

    def admin_enter_marks(form):
        sid = form.get("student_id", "").strip()
        code = form.get("course_code", "").strip().upper()
        semester = form.get("semester", "").strip() or "Fall 2026"
        try:
            marks = float(form.get("marks", ""))
            letter, _ = grading.marks_to_grade(marks)
        except ValueError:
            return "Marks must be between 0 and 100", "danger"
        db = get_db()
        if get_student(sid) is None:
            return f"Unknown student {sid}", "danger"
        if not db.execute("SELECT 1 FROM courses WHERE code = ?", (code,)).fetchone():
            return f"Unknown course {code}", "danger"
        db.execute("INSERT OR REPLACE INTO grades (student_id, course_code, marks, semester) "
                   "VALUES (?, ?, ?, ?)", (sid, code, marks, semester))
        db.commit()
        return f"Marks saved: {sid} {code} = {marks:g} ({letter})", "success"

    # ------------------------------------------------------------- JSON API
    @app.post("/api/login")
    def api_login():
        data = request.get_json(silent=True) or {}
        status, msg = do_login(str(data.get("student_id", "")).strip(),
                               str(data.get("password", "")))
        return jsonify(ok=status == 200, message=msg) if status == 200 else \
            (jsonify(ok=False, error=msg), status)

    @app.post("/api/logout")
    def api_logout():
        session.clear()
        return jsonify(ok=True)

    @app.post("/api/register")
    @login_required
    def api_register():
        data = request.get_json(silent=True) or {}
        codes = data.get("courses")
        if not isinstance(codes, list):
            return jsonify(ok=False, error="courses must be a list of course codes"), 400
        status, msg, total = do_register(session["student_id"], [str(c) for c in codes])
        if status == 200:
            return jsonify(ok=True, message=msg, total_ch=total)
        return jsonify(ok=False, error=msg), status

    @app.get("/api/fee")
    @login_required
    def api_fee():
        challan = fee_for(session["student_id"])
        if challan is None:
            return jsonify(ok=False, error="No courses registered"), 404
        return jsonify(ok=True, **challan)

    @app.get("/api/results")
    @login_required
    def api_results():
        items, gpa = results_for(session["student_id"])
        student = get_student(session["student_id"])
        return jsonify(ok=True, results=items, gpa=gpa, cgpa=student["cgpa"],
                       probation=grading.is_on_probation(student["cgpa"]))

    @app.post("/api/grade")
    def api_grade():
        """Marks -> grade checker (BR-06), handy for Postman BVA tests."""
        data = request.get_json(silent=True) or {}
        try:
            letter, points = grading.marks_to_grade(data.get("marks"))
        except ValueError as exc:
            return jsonify(ok=False, error=str(exc)), 400
        return jsonify(ok=True, grade=letter, points=points)

    # -------------------------------------------------------------- errors
    @app.errorhandler(500)
    def server_error(_exc):
        # TR-17/TR-19: never show a stack trace to the user
        return render_template("error.html", message="Something went wrong. Please try again."), 500

    return app


app = create_app()
