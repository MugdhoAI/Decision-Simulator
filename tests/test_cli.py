from decision_simulator.cli import build_parser


def test_parser_accepts_multiple_options():
    args = build_parser().parse_args(
        ["--decision", "Study or work", "--option", "Study", "--option", "Work", "--rounds", "3"]
    )
    assert args.decision == "Study or work"
    assert args.options == ["Study", "Work"]
    assert args.rounds == 3


def test_parser_defaults_to_interactive_mode():
    args = build_parser().parse_args([])
    assert args.decision is None
    assert args.options is None
    assert args.rounds == 2
    assert args.model is None
    assert args.max_tokens == 600


def test_parser_accepts_model_and_max_tokens():
    args = build_parser().parse_args(
        ["--decision", "D", "--option", "A", "--option", "B",
         "--model", "claude-opus-4-5", "--max-tokens", "300"]
    )
    assert args.model == "claude-opus-4-5"
    assert args.max_tokens == 300


def test_main_passes_model_to_client(monkeypatch):
    from decision_simulator.cli import main

    seen = {}

    class StubClient:
        def __init__(self, model=None, timeout=30.0, max_retries=2):
            seen["model"] = model

        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"

    monkeypatch.setattr("decision_simulator.cli.ClaudeClient", StubClient)
    assert main(
        ["--decision", "A or B", "--option", "A", "--option", "B",
         "--rounds", "1", "--model", "claude-opus-4-5"],
    ) == 0
    assert seen["model"] == "claude-opus-4-5"


def test_main_passes_max_tokens_to_client():
    from decision_simulator.cli import main

    class FakeClient:
        def __init__(self):
            self.seen = []

        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            self.seen.append(max_tokens)
            return "test response"

    client = FakeClient()
    assert main(
        ["--decision", "A or B", "--option", "A", "--option", "B",
         "--rounds", "1", "--max-tokens", "300"],
        client=client,
    ) == 0
    assert client.seen == [300, 300]


def test_main_rejects_max_tokens_below_one():
    from decision_simulator.cli import main

    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"

    import pytest

    with pytest.raises(SystemExit):
        main(
            ["--decision", "A or B", "--option", "A", "--option", "B", "--max-tokens", "0"],
            client=FakeClient(),
        )


def test_cli_noninteractive_mode_runs_without_api():
    from decision_simulator.cli import main

    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"

    assert main(
        ["--decision", "A or B", "--option", "A", "--option", "B", "--rounds", "1"],
        client=FakeClient(),
    ) == 0


def test_cli_rejects_rounds_below_one_before_prompting(monkeypatch):
    # Regression test: an invalid --rounds used to be checked only after
    # the interactive prompts had already run, so the user answered
    # every question before learning the run would not start.
    from decision_simulator.cli import main

    import pytest

    def must_not_prompt(prompt_text=""):
        raise AssertionError("should not prompt when --rounds is invalid")

    monkeypatch.setattr("builtins.input", must_not_prompt)
    with pytest.raises(SystemExit):
        main(["--rounds", "0"])


def test_cli_rejects_rounds_above_ten_before_prompting(monkeypatch):
    from decision_simulator.cli import main

    import pytest

    def must_not_prompt(prompt_text=""):
        raise AssertionError("should not prompt when --rounds is invalid")

    monkeypatch.setattr("builtins.input", must_not_prompt)
    with pytest.raises(SystemExit):
        main(["--rounds", "11"])


def test_cli_writes_markdown_report_for_md_output(tmp_path):
    from decision_simulator.cli import main

    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"

    output = tmp_path / "reports" / "debate.md"
    assert main(
        ["--decision", "A or B", "--option", "A", "--option", "B",
         "--rounds", "1", "--output", str(output)],
        client=FakeClient(),
    ) == 0
    text = output.read_text(encoding="utf-8")
    assert "# Decision: A or B" in text
    assert "Future You: A: test response" in text


def test_cli_interactive_eof_cancels_cleanly(monkeypatch):
    # Regression test: closing the input stream at a prompt (Ctrl+D,
    # or piped stdin running out) used to escape main() as an
    # EOFError traceback instead of cancelling like Ctrl+C does.
    from decision_simulator.cli import main

    def closed_input(prompt_text=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", closed_input)
    assert main([]) == 130


def test_cli_failing_client_exits_cleanly(capsys):
    # Regression test: when the client raises RuntimeError (for
    # example, ClaudeClient reporting that Anthropic returned no
    # text content), main() used to let it escape as a traceback
    # instead of exiting cleanly with an Error message.
    from decision_simulator.cli import main

    class FailingClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            raise RuntimeError("Anthropic returned no text content.")

    result = main(
        ["--decision", "A or B", "--option", "A", "--option", "B", "--rounds", "1"],
        client=FailingClient(),
    )
    assert result == 1
    captured = capsys.readouterr()
    assert "Error: Anthropic returned no text content." in captured.err


def test_cli_rejects_output_with_unknown_extension():
    # Regression test: --output report.txt used to run the whole
    # simulation and then quietly write JSON into a .txt file.
    from decision_simulator.cli import main

    import pytest

    class FakeClient:
        def __init__(self):
            self.calls = 0

        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            self.calls += 1
            return "test response"

    client = FakeClient()
    with pytest.raises(SystemExit):
        main(
            ["--decision", "A or B", "--option", "A", "--option", "B",
             "--rounds", "1", "--output", "report.txt"],
            client=client,
        )
    assert client.calls == 0


def test_parser_defaults_timeout_to_30_seconds():
    args = build_parser().parse_args([])
    assert args.timeout == 30.0


def test_main_passes_timeout_to_client(monkeypatch):
    from decision_simulator.cli import main

    seen = {}

    class StubClient:
        def __init__(self, model=None, timeout=30.0, max_retries=2):
            seen["timeout"] = timeout

        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"

    monkeypatch.setattr("decision_simulator.cli.ClaudeClient", StubClient)
    assert main(
        ["--decision", "A or B", "--option", "A", "--option", "B",
         "--rounds", "1", "--timeout", "12.5"],
    ) == 0
    assert seen["timeout"] == 12.5


def test_main_rejects_non_positive_timeout():
    from decision_simulator.cli import main

    import pytest

    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"

    with pytest.raises(SystemExit):
        main(
            ["--decision", "A or B", "--option", "A", "--option", "B", "--timeout", "0"],
            client=FakeClient(),
        )


def test_parser_defaults_retries_to_two():
    assert build_parser().parse_args([]).retries == 2


def test_main_passes_retries_to_client(monkeypatch):
    from decision_simulator.cli import main
    seen = {}
    class StubClient:
        def __init__(self, model=None, timeout=30.0, max_retries=2):
            seen["retries"] = max_retries
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"
    monkeypatch.setattr("decision_simulator.cli.ClaudeClient", StubClient)
    assert main(["--decision", "A or B", "--option", "A", "--option", "B",
                 "--rounds", "1", "--retries", "5"]) == 0
    assert seen["retries"] == 5


def test_main_rejects_negative_retries():
    from decision_simulator.cli import main
    import pytest
    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"
    with pytest.raises(SystemExit):
        main(["--decision", "A or B", "--option", "A", "--option", "B",
              "--retries", "-1"], client=FakeClient())


def test_main_reads_context_from_file(tmp_path, capsys):
    from decision_simulator.cli import main
    seen = {}
    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            seen["system"] = system_prompt
            return "test response"
    context_file = tmp_path / "context.txt"
    context_file.write_text("  I value\n family  ", encoding="utf-8")
    assert main(["--decision", "A or B", "--option", "A", "--option", "B",
                 "--rounds", "1", "--context-file", str(context_file)],
                client=FakeClient()) == 0
    assert "decision: I value family" in seen["system"]


def test_main_rejects_context_and_context_file_together(tmp_path):
    from decision_simulator.cli import main
    import pytest
    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"
    with pytest.raises(SystemExit):
        main(["--decision", "A or B", "--option", "A", "--option", "B",
              "--context", "inline", "--context-file", str(tmp_path / "c.txt")],
             client=FakeClient())


def test_main_missing_context_file_exits_cleanly(tmp_path, capsys):
    from decision_simulator.cli import main
    class FakeClient:
        def generate(self, system_prompt, user_prompt, *, max_tokens=600):
            return "test response"
    result = main(["--decision", "A or B", "--option", "A", "--option", "B",
                   "--context-file", str(tmp_path / "missing.txt")],
                  client=FakeClient())
    assert result == 1
    assert "Error:" in capsys.readouterr().err
