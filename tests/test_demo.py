from decision_simulator.cli import main
from decision_simulator.demo import DemoClient


def test_demo_client_is_deterministic_and_names_choice():
    client = DemoClient()
    prompt = "The choice you made was: Study abroad\nOther choices were: Stay"
    first = client.generate(prompt, "Give your honest take")
    second = client.generate(prompt, "Give your honest take")
    assert first == second
    assert "Study abroad" in first


def test_demo_mode_runs_without_api_key(capsys):
    assert main(["--demo", "--decision", "A or B", "--option", "A", "--option", "B", "--rounds", "1"]) == 0
    assert "Demo reply" in capsys.readouterr().out
