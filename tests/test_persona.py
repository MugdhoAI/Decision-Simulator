"""Tests for src/persona.py"""

import pytest

from decision_simulator.persona import build_personas


def test_build_personas_creates_one_per_option():
    personas = build_personas(
        decision="Take the scholarship or stay and grow the startup",
        options=["Took the scholarship", "Stayed and grew the startup"],
        user_context="Founder of an early-stage agri-tech startup in Bangladesh",
    )
    assert len(personas) == 2
    assert personas[0].choice == "Took the scholarship"
    assert personas[1].choice == "Stayed and grew the startup"


def test_persona_system_prompt_includes_decision_and_choice():
    decision = "Move abroad or stay"
    options = ["Moved abroad", "Stayed home"]
    personas = build_personas(decision=decision, options=options, user_context="")

    for persona, option in zip(personas, options):
        assert decision in persona.system_prompt
        assert option in persona.system_prompt
        assert persona.label == f"Future You: {option}"


def test_build_personas_requires_at_least_two_options():
    with pytest.raises(ValueError):
        build_personas(decision="Some decision", options=["Only one option"], user_context="")


def test_persona_history_starts_empty():
    personas = build_personas(decision="Decision", options=["A", "B"], user_context="context")
    assert all(persona.history == [] for persona in personas)


def test_persona_prompt_notes_missing_context():
    personas = build_personas(decision="Move or stay", options=["Move", "Stay"], user_context="   ")
    assert all("Background on the user making this decision: none given" in p.system_prompt for p in personas)


def test_persona_prompt_collapses_context_whitespace():
    personas = build_personas(decision="Move or stay", options=["Move", "Stay"], user_context="  I  value\n family  ")
    assert all("decision: I value family" in p.system_prompt for p in personas)


def test_persona_prompt_names_the_alternatives():
    personas = build_personas(
        decision="Move, stay, or wait",
        options=["Moved abroad", "Stayed home", "Waited a year"],
        user_context="",
    )
    assert "other choices on the table were: Stayed home, Waited a year" in personas[0].system_prompt
    assert "other choices on the table were: Moved abroad, Waited a year" in personas[1].system_prompt


def test_stance_preset_changes_prompt():
    from decision_simulator.persona import build_personas
    cautious = build_personas("A or B", ["A", "B"], "", stance="cautious")
    assert "Lean cautious" in cautious[0].system_prompt


def test_unknown_stance_rejected():
    import pytest
    from decision_simulator.persona import build_personas
    with pytest.raises(ValueError):
        build_personas("A or B", ["A", "B"], "", stance="wild")
