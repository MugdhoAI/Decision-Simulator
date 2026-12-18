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


def test_dry_run_prints_prompts_without_client(capsys):
    class ExplodingClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            raise AssertionError("dry run must not call the model")

    assert main(
        ["--dry-run", "--decision", "A or B", "--option", "A", "--option", "B"],
        client=ExplodingClient(),
    ) == 0
    out = capsys.readouterr().out
    assert "Future You: A" in out and "Future You: B" in out


def test_context_dash_reads_stdin(monkeypatch, capsys):
    import io
    monkeypatch.setattr("sys.stdin", io.StringIO("family matters\\nand budget is tight"))
    assert main(["--demo", "--decision", "A or B", "--option", "A", "--option", "B",
                 "--rounds", "1", "--context", "-", "--json"]) == 0
    assert "family matters and budget is tight" in capsys.readouterr().out
