"""Results and GPA rules (BR-06, BR-07)."""

# BR-06: (minimum marks, letter, grade points), checked from the top down
GRADE_SCALE = [
    (85, "A", 4.0),
    (80, "B+", 3.5),
    (75, "B", 3.0),
    (70, "C+", 2.5),
    (65, "C", 2.0),
    (50, "D", 1.0),
    (0, "F", 0.0),
]

PASSING_GRADES = {"A", "B+", "B", "C+", "C", "D"}   # BR-04: D or better
PROBATION_CGPA = 2.0


def marks_to_grade(marks):
    """Return (letter, points) for marks 0-100. Raise ValueError otherwise."""
    if isinstance(marks, bool) or not isinstance(marks, (int, float)):
        raise ValueError("Marks must be a number between 0 and 100")
    if marks < 0 or marks > 100:
        raise ValueError("Marks must be between 0 and 100")
    for minimum, letter, points in GRADE_SCALE:
        if marks >= minimum:
            return letter, points


def calculate_gpa(results):
    """BR-07: results is a list of (marks, credit_hours) tuples.

    GPA = sum(points x credit hours) / sum(credit hours), rounded to 2 decimals.
    An empty list (new student) returns 0.0 instead of crashing.
    """
    if not results:
        return 0.0
    points = sum(marks_to_grade(m)[1] * ch for m, ch in results)
    hours = sum(ch for _, ch in results)
    return round(points / hours, 2)


def is_passing(letter):
    return letter in PASSING_GRADES


def is_on_probation(cgpa):
    """A student with no CGPA yet (new student) is not on probation."""
    return cgpa is not None and cgpa < PROBATION_CGPA
