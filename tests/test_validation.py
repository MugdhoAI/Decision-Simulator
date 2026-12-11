import pytest
from decision_simulator.validation import clean_context, validate_decision, validate_options

def test_validate_decision_rejects_blank():
    with pytest.raises(ValueError):
        validate_decision("   ")

def test_validate_options_rejects_blank():
    with pytest.raises(ValueError):
        validate_options(["A", " "])

def test_validate_options_rejects_duplicates_case_insensitively():
    with pytest.raises(ValueError):
        validate_options(["Study", "study"])

def test_validate_options_strips_values():
    assert validate_options([" A ", " B "]) == ["A", "B"]

def test_validate_decision_collapses_repeated_whitespace():
    assert validate_decision("  Study   abroad\n or\tstay  ") == "Study abroad or stay"

def test_validate_options_collapses_repeated_whitespace():
    assert validate_options(["Study  abroad", "Stay   home"]) == ["Study abroad", "Stay home"]

def test_validate_options_rejects_duplicates_after_collapsing():
    with pytest.raises(ValueError):
        validate_options(["Study abroad", "Study   abroad"])


def test_validate_options_rejects_more_than_eight():
    with pytest.raises(ValueError, match="at most 8"):
        validate_options([f"Option {i}" for i in range(9)])


def test_validate_options_accepts_exactly_eight():
    options = [f"Option {i}" for i in range(8)]
    assert validate_options(options) == options


def test_clean_context_collapses_whitespace():
    assert clean_context("  I  value\n family\tand  time ") == "I value family and time"


def test_clean_context_keeps_blank_empty():
    assert clean_context("   \n  ") == ""
