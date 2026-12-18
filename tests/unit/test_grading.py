"""Unit tests for services/grading.py - BR-06 (BVA, EP) and BR-07 (white box)."""
import pytest

from services.grading import calculate_gpa, is_on_probation, marks_to_grade


@pytest.mark.parametrize("tc, marks, grade", [
    pytest.param("TC-GPA-01", 49, "F", marks=pytest.mark.tc("TC-GPA-01")),
    pytest.param("TC-GPA-02", 50, "D", marks=pytest.mark.tc("TC-GPA-02")),
    pytest.param("TC-GPA-03", 64, "D", marks=pytest.mark.tc("TC-GPA-03")),
    pytest.param("TC-GPA-04", 65, "C", marks=pytest.mark.tc("TC-GPA-04")),
    pytest.param("TC-GPA-05", 84, "B+", marks=pytest.mark.tc("TC-GPA-05")),
    pytest.param("TC-GPA-06", 85, "A", marks=pytest.mark.tc("TC-GPA-06")),
    pytest.param("TC-GPA-07", 100, "A", marks=pytest.mark.tc("TC-GPA-07")),
    pytest.param("TC-GPA-08", 0, "F", marks=pytest.mark.tc("TC-GPA-08")),
])
def test_marks_boundaries(tc, marks, grade):
    assert marks_to_grade(marks)[0] == grade


@pytest.mark.tc("TC-GPA-12")
@pytest.mark.parametrize("marks, grade, points", [
    (69, "C", 2.0), (70, "C+", 2.5), (74, "C+", 2.5), (75, "B", 3.0),
    (79, "B", 3.0), (80, "B+", 3.5), (84.5, "B+", 3.5),
])
def test_other_grade_boundaries(marks, grade, points):
    assert marks_to_grade(marks) == (grade, points)


@pytest.mark.tc("TC-GPA-09")
@pytest.mark.parametrize("marks", [-1, 101, -0.5, 100.5, "abc", None, True])
def test_invalid_marks_rejected(marks):
    with pytest.raises(ValueError):
        marks_to_grade(marks)


@pytest.mark.tc("TC-GPA-10")
def test_gpa_is_weighted_by_credit_hours():
    # A (4.0) x 3 + C+ (2.5) x 4 = 22 / 7 = 3.142857 -> 3.14
    assert calculate_gpa([(90, 3), (72, 4)]) == 3.14


@pytest.mark.tc("TC-GPA-11")
def test_gpa_rounded_to_two_decimals():
    # B+ x 3 + A x 4 = 10.5 + 16 = 26.5 / 7 = 3.785714 -> 3.79
    assert calculate_gpa([(82, 3), (88, 4)]) == 3.79


# ---------------------------------------------------------------- white box paths of calculate_gpa
@pytest.mark.tc("TC-WB-08")
def test_gpa_empty_list_returns_zero_not_crash():
    assert calculate_gpa([]) == 0.0


@pytest.mark.tc("TC-WB-09")
def test_gpa_single_course():
    assert calculate_gpa([(77, 3)]) == 3.0


@pytest.mark.tc("TC-WB-10")
def test_gpa_many_courses_all_grades():
    results = [(95, 3), (81, 3), (76, 3), (71, 3), (66, 3), (55, 3), (30, 3)]
    # (4 + 3.5 + 3 + 2.5 + 2 + 1 + 0) * 3 / 21 = 2.2857 -> 2.29
    assert calculate_gpa(results) == 2.29


@pytest.mark.tc("TC-REG-05", "TC-REG-06")
@pytest.mark.parametrize("cgpa, expected", [(1.99, True), (2.0, False), (None, False)])
def test_probation_boundary(cgpa, expected):
    assert is_on_probation(cgpa) is expected
