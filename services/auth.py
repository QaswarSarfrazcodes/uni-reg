"""Authentication rules (BR-01, BR-02).

Pure functions only: no Flask, no database. This keeps them easy to unit
test (white box) and easy to explain in the viva.
"""
import re

# BR-01: FA23-BSE-001 -> 2 letters, 2 digits, dash, 3 letters, dash, 3 digits
STUDENT_ID_PATTERN = re.compile(r"^[A-Z]{2}\d{2}-[A-Z]{3}-\d{3}$")

PASSWORD_MIN = 8
PASSWORD_MAX = 16
MAX_FAILED_ATTEMPTS = 3          # BR-02
DEFAULT_LOCK_SECONDS = 15 * 60   # BR-02: 15 minutes

# Possible results of a login attempt (state transition testing, BR-02)
OK = "OK"                  # logged in, counter reset to 0
FAILED = "FAILED"          # wrong password, still unlocked
LOCKED_NOW = "LOCKED_NOW"  # this failure was the 3rd one, account is now locked
LOCKED = "LOCKED"          # account was already locked, attempt ignored


def validate_student_id(student_id):
    """Return True if the ID matches the BR-01 format exactly."""
    if not isinstance(student_id, str):
        return False
    return bool(STUDENT_ID_PATTERN.match(student_id))


def validate_password(password):
    """BR-01: 8-16 characters, at least 1 uppercase letter and 1 digit.

    Returns (ok, message).
    """
    message = "Password must be 8-16 characters with at least 1 uppercase letter and 1 digit"
    if not isinstance(password, str):
        return False, message
    if not (PASSWORD_MIN <= len(password) <= PASSWORD_MAX):
        return False, message
    if not any(ch.isupper() for ch in password):
        return False, message
    if not any(ch.isdigit() for ch in password):
        return False, message
    return True, "OK"


def check_login(failed_attempts, locked_until, password_correct, now,
                lock_seconds=DEFAULT_LOCK_SECONDS):
    """Apply BR-02 to one login attempt.

    failed_attempts : consecutive failures stored for the student
    locked_until    : timestamp (seconds) until which the account is locked, or None
    password_correct: result of the password check
    now             : current timestamp in seconds (passed in so tests need no waiting)

    Returns (result, new_failed_attempts, new_locked_until).
    """
    if locked_until is not None and now < locked_until:
        # Invalid transition: even the correct password cannot log in while locked
        return LOCKED, failed_attempts, locked_until

    if locked_until is not None and now >= locked_until:
        # Lock time is over: back to the "0 failures" state
        failed_attempts = 0
        locked_until = None

    if password_correct:
        return OK, 0, None

    failed_attempts += 1
    if failed_attempts >= MAX_FAILED_ATTEMPTS:
        return LOCKED_NOW, failed_attempts, now + lock_seconds
    return FAILED, failed_attempts, None
