"""Unit tests for services/fee.py - BR-08/09 decision table, BR-10 BVA, basis paths."""
import pytest

from services.fee import RegistrationClosed, calculate_fee, fee_breakdown


@pytest.mark.tc("TC-FEE-01")
@pytest.mark.parametrize("ch, expected", [(12, 77000), (18, 113000), (21, 131000)])
def test_tuition_plus_fixed_charge(ch, expected):
    assert calculate_fee(ch, 3.0, False, False, 0) == expected


# Decision table (18 CH -> tuition 108,000; fixed 5,000). R8 is TC-FEE-01.
@pytest.mark.parametrize("rule, cgpa, need, sibling, expected", [
    pytest.param("R1", 3.6, True, True, 48200, marks=pytest.mark.tc("TC-FEE-02")),
    pytest.param("R2", 3.6, True, False, 59000, marks=pytest.mark.tc("TC-FEE-03")),
    pytest.param("R3", 3.6, False, True, 48200, marks=pytest.mark.tc("TC-FEE-04")),
    pytest.param("R4", 3.6, False, False, 59000, marks=pytest.mark.tc("TC-FEE-05")),
    pytest.param("R5", 3.0, True, True, 69800, marks=pytest.mark.tc("TC-FEE-06")),
    pytest.param("R6", 3.0, True, False, 86000, marks=pytest.mark.tc("TC-FEE-07")),
    pytest.param("R7", 3.0, False, True, 96800, marks=pytest.mark.tc("TC-FEE-08")),
    pytest.param("R8", 3.0, False, False, 113000, marks=pytest.mark.tc("TC-FEE-01")),
])
def test_fee_decision_table(rule, cgpa, need, sibling, expected):
    assert calculate_fee(18, cgpa, need, sibling, 0) == expected


@pytest.mark.tc("TC-FEE-03", "TC-FEE-05")
@pytest.mark.parametrize("cgpa, expected", [(3.49, 113000), (3.5, 59000)])
def test_merit_cgpa_boundary(cgpa, expected):
    assert calculate_fee(18, cgpa, False, False, 0) == expected


# BR-10 late fine boundaries
@pytest.mark.tc("TC-FEE-12")
def test_no_fine_on_time():
    assert calculate_fee(18, 3.0, False, False, 0) == 113000


@pytest.mark.tc("TC-FEE-09")
def test_late_fine_day_1():
    assert calculate_fee(18, 3.0, False, False, 1) == 115000


@pytest.mark.tc("TC-FEE-10")
def test_late_fine_day_7():
    assert calculate_fee(18, 3.0, False, False, 7) == 115000


@pytest.mark.tc("TC-FEE-11")
def test_closed_after_day_7():
    with pytest.raises(RegistrationClosed):
        calculate_fee(18, 3.0, False, False, 8)


@pytest.mark.tc("TC-FEE-02")
def test_breakdown_shows_capped_discount():
    b = fee_breakdown(18, 3.75, True, True, 0)
    assert b["discount_percent"] == 60
    assert b["discount_amount"] == 64800
    assert b["total"] == 48200


# Basis path testing: V(G) = 6 decisions + 1 = 7 independent paths
@pytest.mark.parametrize("tc, args, expected", [
    pytest.param("TC-WB-02", (18, 3.0, False, False, 0), 113000, marks=pytest.mark.tc("TC-WB-02")),
    pytest.param("TC-WB-03", (18, 3.6, False, False, 0), 59000, marks=pytest.mark.tc("TC-WB-03")),
    pytest.param("TC-WB-04", (18, 3.0, True, False, 0), 86000, marks=pytest.mark.tc("TC-WB-04")),
    pytest.param("TC-WB-05", (18, 3.0, False, True, 0), 96800, marks=pytest.mark.tc("TC-WB-05")),
    pytest.param("TC-WB-06", (18, 3.6, False, True, 0), 48200, marks=pytest.mark.tc("TC-WB-06")),
    pytest.param("TC-WB-07", (18, 3.0, False, False, 3), 115000, marks=pytest.mark.tc("TC-WB-07")),
])
def test_basis_paths(tc, args, expected):
    assert calculate_fee(*args) == expected


@pytest.mark.tc("TC-WB-01")
def test_basis_path_d1_true_raises():
    with pytest.raises(RegistrationClosed):
        calculate_fee(18, 3.0, False, False, 8)
