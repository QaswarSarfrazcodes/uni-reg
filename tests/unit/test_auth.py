"""Unit tests for services/auth.py - BR-01 (EP, BVA) and BR-02 (state transition)."""
import pytest

from services import auth

LOCK = 900  # 15 minutes in seconds


# ---------------------------------------------------------------- BR-01: ID format (EP)
@pytest.mark.tc("TC-AUTH-01")
def test_valid_student_id_accepted():
    assert auth.validate_student_id("FA23-BSE-001") is True


@pytest.mark.tc("TC-AUTH-02")
@pytest.mark.parametrize("sid", ["FA23BSE001", "FA23-BSE001", "F23-BSE-001", "FA23-BS-001",
                                 "FA23-BSE-0011", "FA2X-BSE-001"])
def test_wrong_id_format_rejected(sid):
    assert auth.validate_student_id(sid) is False


@pytest.mark.tc("TC-AUTH-03")
@pytest.mark.parametrize("sid", ["fa23-bse-001", "", "   ", None, "' OR '1'='1"])
def test_lowercase_empty_or_odd_id_rejected(sid):
    assert auth.validate_student_id(sid) is False


# ---------------------------------------------------------------- BR-01: password (BVA)
@pytest.mark.tc("TC-AUTH-04")
def test_password_7_chars_rejected():
    assert auth.validate_password("Pass123")[0] is False          # 7


@pytest.mark.tc("TC-AUTH-05")
def test_password_8_chars_accepted():
    assert auth.validate_password("Pass1234")[0] is True          # 8


@pytest.mark.tc("TC-AUTH-06")
def test_password_16_chars_accepted():
    assert auth.validate_password("Pass1234Pass1234")[0] is True  # 16


@pytest.mark.tc("TC-AUTH-07")
def test_password_17_chars_rejected():
    assert auth.validate_password("Pass1234Pass12345")[0] is False  # 17


@pytest.mark.tc("TC-AUTH-04")
@pytest.mark.parametrize("pw", ["password1", "PASSWORDX", "", None])
def test_password_missing_uppercase_or_digit_rejected(pw):
    assert auth.validate_password(pw)[0] is False


# ---------------------------------------------------------------- BR-02: state transition
@pytest.mark.tc("TC-AUTH-08")
def test_third_failure_locks_account():
    result, failed, locked_until = auth.check_login(2, None, False, now=1000, lock_seconds=LOCK)
    assert result == auth.LOCKED_NOW
    assert failed == 3
    assert locked_until == 1000 + LOCK


@pytest.mark.tc("TC-AUTH-08")
def test_first_and_second_failures_do_not_lock():
    assert auth.check_login(0, None, False, now=1000)[:2] == (auth.FAILED, 1)
    assert auth.check_login(1, None, False, now=1000)[:2] == (auth.FAILED, 2)


@pytest.mark.tc("TC-AUTH-09")
def test_correct_password_while_locked_stays_locked():
    result, failed, locked_until = auth.check_login(3, 1900, True, now=1500)
    assert result == auth.LOCKED
    assert locked_until == 1900


@pytest.mark.tc("TC-AUTH-10")
def test_correct_password_after_lock_expires_logs_in():
    result, failed, locked_until = auth.check_login(3, 1900, True, now=1900)
    assert (result, failed, locked_until) == (auth.OK, 0, None)


@pytest.mark.tc("TC-AUTH-10")
def test_wrong_password_after_lock_expires_starts_from_zero():
    result, failed, _ = auth.check_login(3, 1900, False, now=2000)
    assert (result, failed) == (auth.FAILED, 1)


@pytest.mark.tc("TC-AUTH-11")
def test_success_after_two_failures_resets_counter():
    assert auth.check_login(2, None, True, now=1000) == (auth.OK, 0, None)
