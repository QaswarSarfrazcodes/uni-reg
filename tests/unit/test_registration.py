"""Unit tests for services/registration.py - BR-03/04/05/10 (BVA, EP, white box)."""
from datetime import date, timedelta

import pytest

from services.registration import (CLOSED, LATE, NOT_OPEN, OPEN, can_register,
                                   check_credit_hours, window_status)


# ---------------------------------------------------------------- BR-03 BVA
@pytest.mark.parametrize("ch, cgpa, ok, message", [
    pytest.param(11, 3.0, False, "Minimum 12 credit hours", marks=pytest.mark.tc("TC-REG-01")),
    pytest.param(12, 3.0, True, "OK", marks=pytest.mark.tc("TC-REG-02")),
    pytest.param(21, 3.0, True, "OK", marks=pytest.mark.tc("TC-REG-03")),
    pytest.param(22, 3.0, False, "Maximum 21 credit hours", marks=pytest.mark.tc("TC-REG-04")),
    pytest.param(15, 1.8, True, "OK", marks=pytest.mark.tc("TC-REG-05")),
    pytest.param(16, 1.8, False, "Probation limit is 15", marks=pytest.mark.tc("TC-REG-06")),
])
def test_credit_hour_boundaries(ch, cgpa, ok, message):
    assert check_credit_hours(ch, cgpa) == (ok, message)


@pytest.mark.tc("TC-REG-02", "TC-REG-03")
def test_new_student_without_cgpa_uses_normal_limits():
    assert check_credit_hours(18, None) == (True, "OK")


# ---------------------------------------------------------------- helpers
def course(code, ch=3, prereq=None, slot=None, seats=10, capacity=50):
    return {"code": code, "credit_hours": ch, "prerequisite": prereq,
            "slot": slot or f"slot-{code}", "seats_taken": seats, "capacity": capacity}


FOUR = [course(c) for c in ("A1", "A2", "A3", "A4")]   # 12 CH, no problems


# ---------------------------------------------------------------- BR-04 prerequisites (EP)
@pytest.mark.tc("TC-REG-07")
def test_failed_prerequisite_blocks_course():
    ok, msg = can_register(FOUR + [course("OOP", prereq="PF")], 2.4, {"PF": "F"}, OPEN)
    assert not ok and msg == "Prerequisite PF not passed for OOP"


@pytest.mark.tc("TC-REG-08")
def test_missing_prerequisite_blocks_course():
    ok, msg = can_register(FOUR + [course("OOP", prereq="PF")], 3.0, {}, OPEN)
    assert not ok and "Prerequisite PF not passed" in msg


@pytest.mark.tc("TC-REG-07")
def test_grade_d_counts_as_passed():
    ok, _ = can_register(FOUR + [course("OOP", prereq="PF")], 3.0, {"PF": "D"}, OPEN)
    assert ok


# ---------------------------------------------------------------- BR-05 duplicate / clash / seats
@pytest.mark.tc("TC-REG-09")
def test_same_course_twice_rejected():
    ok, msg = can_register(FOUR + [course("A1")], 3.0, {}, OPEN)
    assert not ok and msg == "Course A1 selected twice"


@pytest.mark.tc("TC-REG-10", "TC-NFR-03")
def test_time_clash_rejected_with_clear_message():
    ok, msg = can_register(FOUR + [course("X", slot="Mon-08"), course("Y", slot="Mon-08")],
                           3.0, {}, OPEN)
    assert not ok and msg == "Time clash between X and Y"


@pytest.mark.tc("TC-REG-11")
def test_full_course_rejected():
    ok, msg = can_register(FOUR + [course("SE-301", seats=50)], 3.0, {}, OPEN)
    assert not ok and msg == "No seats available in SE-301"


@pytest.mark.tc("TC-REG-12")
def test_last_seat_49_of_50_accepted():
    ok, _ = can_register(FOUR + [course("HCI-201", seats=49)], 3.0, {}, OPEN)
    assert ok


# ---------------------------------------------------------------- BR-10 window (BVA on dates)
END = date(2026, 12, 10)
START = date(2026, 12, 1)


@pytest.mark.tc("TC-REG-13")
def test_before_start_not_open():
    assert window_status(START, END, START - timedelta(days=1)) == (NOT_OPEN, 0)


@pytest.mark.tc("TC-FEE-12")
@pytest.mark.parametrize("today", [START, END])
def test_inside_window_open(today):
    assert window_status(START, END, today) == (OPEN, 0)


@pytest.mark.tc("TC-FEE-09")
def test_day_1_after_end_is_late():
    assert window_status(START, END, END + timedelta(days=1)) == (LATE, 1)


@pytest.mark.tc("TC-FEE-10")
def test_day_7_after_end_is_late():
    assert window_status(START, END, END + timedelta(days=7)) == (LATE, 7)


@pytest.mark.tc("TC-FEE-11")
def test_day_8_after_end_is_closed():
    assert window_status(START, END, END + timedelta(days=8)) == (CLOSED, 8)


# ---------------------------------------------------------------- white box: can_register() paths
@pytest.mark.tc("TC-WB-11")
def test_path_window_closed():
    assert can_register(FOUR, 3.0, {}, CLOSED) == (False, "Registration closed")


@pytest.mark.tc("TC-WB-12")
def test_path_window_not_open():
    assert can_register(FOUR, 3.0, {}, NOT_OPEN) == (False, "Registration is not open yet")


@pytest.mark.tc("TC-WB-13")
def test_path_empty_selection():
    assert can_register([], 3.0, {}, OPEN) == (False, "Select at least one course")


@pytest.mark.tc("TC-WB-14")
def test_path_all_checks_pass_in_late_window():
    assert can_register(FOUR, 3.0, {}, LATE) == (True, "OK")
