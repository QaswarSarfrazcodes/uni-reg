"""Course registration rules (BR-03, BR-04, BR-05, BR-10)."""
from datetime import date

from services.grading import is_on_probation, is_passing

MIN_CH, MAX_CH, PROBATION_MAX = 12, 21, 15   # BR-03
COURSE_CAPACITY = 50                         # BR-05
LATE_DAYS_ALLOWED = 7                        # BR-10

# Registration window states (BR-10)
NOT_OPEN = "NOT_OPEN"
OPEN = "OPEN"
LATE = "LATE"
CLOSED = "CLOSED"


def check_credit_hours(total_ch, cgpa):
    """BR-03. Returns (ok, message)."""
    if total_ch < MIN_CH:
        return False, "Minimum 12 credit hours"
    if is_on_probation(cgpa) and total_ch > PROBATION_MAX:
        return False, "Probation limit is 15"
    if total_ch > MAX_CH:
        return False, "Maximum 21 credit hours"
    return True, "OK"


def window_status(start, end, today=None):
    """BR-10. Returns (state, days_late). Dates are datetime.date objects."""
    today = today or date.today()
    if today < start:
        return NOT_OPEN, 0
    if today <= end:
        return OPEN, 0
    days_late = (today - end).days
    if days_late <= LATE_DAYS_ALLOWED:
        return LATE, days_late
    return CLOSED, days_late


def can_register(courses, cgpa, past_grades, window_state):
    """Check a whole semester registration against BR-03, BR-04, BR-05, BR-10.

    courses     : list of dicts with code, credit_hours, prerequisite, slot,
                  seats_taken, capacity
    cgpa        : student's CGPA (None for a new student)
    past_grades : dict course_code -> letter grade already earned
    window_state: one of NOT_OPEN, OPEN, LATE, CLOSED

    Returns (ok, message). Checks run in a fixed order so the first problem
    found is the message shown.
    """
    if window_state == NOT_OPEN:
        return False, "Registration is not open yet"
    if window_state == CLOSED:
        return False, "Registration closed"
    if not courses:
        return False, "Select at least one course"

    seen_codes = set()
    slots = {}
    for course in courses:
        code = course["code"]
        if code in seen_codes:
            return False, f"Course {code} selected twice"
        seen_codes.add(code)

        prereq = course.get("prerequisite")
        if prereq and not is_passing(past_grades.get(prereq, "")):
            return False, f"Prerequisite {prereq} not passed for {code}"

        capacity = course.get("capacity", COURSE_CAPACITY)
        if course.get("seats_taken", 0) >= capacity:
            return False, f"No seats available in {code}"

        slot = course.get("slot")
        if slot in slots:
            return False, f"Time clash between {slots[slot]} and {code}"
        slots[slot] = code

    total_ch = sum(c["credit_hours"] for c in courses)
    return check_credit_hours(total_ch, cgpa)
