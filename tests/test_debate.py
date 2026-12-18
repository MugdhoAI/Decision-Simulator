"""Tests for src/debate.py

Uses a fake client so no real API calls or API key are needed to run
the test suite.
"""

import pytest

from decision_simulator.debate import Debate
from decision_simulator.persona import build_personas


class FakeClaudeClient:
    """Stand-in for ClaudeClient that returns deterministic canned replies."""

    def __init__(self):
        self.calls = []

    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 600) -> str:
        self.calls.append((system_prompt, user_prompt, max_tokens))
        return f"reply #{len(self.calls)}"


def test_debate_runs_expected_number_of_turns():
    personas = build_personas(
        decision="Take the scholarship or stay",
        options=["Took it", "Stayed"],
        user_context="",
    )
    client = FakeClaudeClient()
    debate = Debate(client=client, personas=personas, decision="Take the scholarship or stay")

    transcript = debate.run(rounds=2)

    # 2 personas * 2 rounds = 4 turns total
    assert len(transcript) == 4
    assert len(client.calls) == 4


def test_debate_rejects_zero_rounds():
    personas = build_personas(decision="D", options=["A", "B"], user_context="")
    debate = Debate(client=FakeClaudeClient(), personas=personas, decision="D")

    with pytest.raises(ValueError):
        debate.run(rounds=0)


def test_round_two_prompt_includes_transcript_so_far():
    personas = build_personas(decision="D", options=["A", "B"], user_context="")
    client = FakeClaudeClient()
    debate = Debate(client=client, personas=personas, decision="D")

    debate.run(rounds=2)

    # The 3rd call (first persona, round 2) should reference round-1 output
    third_call_user_prompt = client.calls[2][1]
    assert "reply #1" in third_call_user_prompt
    assert "reply #2" in third_call_user_prompt


def test_debate_passes_max_tokens_to_client():
    personas = build_personas(decision="D", options=["A", "B"], user_context="")
    client = FakeClaudeClient()
    debate = Debate(client=client, personas=personas, decision="D")

    debate.run(rounds=1, max_tokens=250)

    assert len(client.calls) == 2
    assert all(call[2] == 250 for call in client.calls)


def test_debate_defaults_to_600_max_tokens():
    personas = build_personas(decision="D", options=["A", "B"], user_context="")
    client = FakeClaudeClient()
    debate = Debate(client=client, personas=personas, decision="D")

    debate.run(rounds=1)

    assert all(call[2] == 600 for call in client.calls)


def test_transcript_lines_are_labelled_by_persona():
    personas = build_personas(decision="D", options=["Path A", "Path B"], user_context="")
    client = FakeClaudeClient()
    debate = Debate(client=client, personas=personas, decision="D")

    transcript = debate.run(rounds=1)

    assert transcript[0].startswith("Future You: Path A:")
    assert transcript[1].startswith("Future You: Path B:")


def test_debate_rejects_max_tokens_below_one_without_calling():
    personas = build_personas(decision="D", options=["A", "B"], user_context="")
    client = FakeClaudeClient()
    debate = Debate(client=client, personas=personas, decision="D")
    with pytest.raises(ValueError, match="max_tokens"):
        debate.run(rounds=1, max_tokens=0)
    assert client.calls == []


def test_debate_rejects_empty_persona_list():
    debate = Debate(client=FakeClaudeClient(), personas=[], decision="D")
    with pytest.raises(ValueError, match="at least one persona"):
        debate.run(rounds=1)


def test_debate_rerun_clears_transcript_and_history():
    personas = build_personas(decision="D", options=["A", "B"], user_context="")
    debate = Debate(client=FakeClaudeClient(), personas=personas, decision="D")
    debate.run(rounds=2)
    transcript = debate.run(rounds=1)
    assert len(transcript) == 2
    assert all(len(persona.history) == 1 for persona in personas)


def test_synthesis_round_appended():
    from decision_simulator.debate import Debate
    from decision_simulator.persona import build_personas

    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "agreed on cost, split on risk"

    debate = Debate(FakeClient(), build_personas("A or B", ["A", "B"], ""), "A or B")
    transcript = debate.run(rounds=1, synthesis=True)
    assert transcript[-1].startswith("Synthesis:")
    assert len(transcript) == 3
