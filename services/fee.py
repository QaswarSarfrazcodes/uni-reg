"""Fee calculation (BR-08, BR-09, BR-10).

calculate_fee() is the white box target from Phase 3:
6 binary decisions (D1-D6) -> cyclomatic complexity V(G) = 6 + 1 = 7.
"""

TUITION_PER_CH = 6000      # BR-08
FIXED_CHARGE = 5000        # BR-08
MERIT_CGPA = 3.5           # BR-09
MERIT_DISCOUNT = 0.50
NEED_DISCOUNT = 0.25
SIBLING_DISCOUNT = 0.15
MAX_DISCOUNT = 0.60
LATE_FINE = 2000           # BR-10
LATE_DAYS_ALLOWED = 7


class RegistrationClosed(Exception):
    """Raised when registration is attempted more than 7 days after the end date."""


def calculate_fee(credit_hours, cgpa, need_based, sibling, days_late):
    if days_late > LATE_DAYS_ALLOWED:                  # D1
        raise RegistrationClosed("Registration closed")
    tuition = credit_hours * TUITION_PER_CH
    discount = 0.0
    if cgpa >= MERIT_CGPA:                             # D2
        discount = MERIT_DISCOUNT
    elif need_based:                                   # D3
        discount = NEED_DISCOUNT
    if sibling:                                        # D4
        discount += SIBLING_DISCOUNT
    if discount > MAX_DISCOUNT:                        # D5
        discount = MAX_DISCOUNT
    total = tuition * (1 - discount) + FIXED_CHARGE
    if days_late > 0:                                  # D6
        total += LATE_FINE
    return round(total)


def fee_breakdown(credit_hours, cgpa, need_based, sibling, days_late):
    """Same rules as calculate_fee(), split into lines for the challan page."""
    total = calculate_fee(credit_hours, cgpa, need_based, sibling, days_late)
    tuition = credit_hours * TUITION_PER_CH
    discount = 0.0
    if cgpa >= MERIT_CGPA:
        discount = MERIT_DISCOUNT
    elif need_based:
        discount = NEED_DISCOUNT
    if sibling:
        discount += SIBLING_DISCOUNT
    discount = min(discount, MAX_DISCOUNT)
    return {
        "credit_hours": credit_hours,
        "tuition": tuition,
        "discount_percent": round(discount * 100),
        "discount_amount": round(tuition * discount),
        "fixed_charge": FIXED_CHARGE,
        "late_fine": LATE_FINE if days_late > 0 else 0,
        "total": total,
    }
