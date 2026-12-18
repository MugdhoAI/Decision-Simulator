from decision_simulator.cli import main
from decision_simulator.config import load_profile

CONFIG = """
[profile.quick]
rounds = 1
max_tokens = 200
stance = "cautious"
"""


def test_load_profile(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(CONFIG, encoding="utf-8")
    assert load_profile(path, "quick") == {"rounds": 1, "max_tokens": 200, "stance": "cautious"}


def test_profile_applies_and_flag_wins(tmp_path, capsys):
    path = tmp_path / "config.toml"
    path.write_text(CONFIG, encoding="utf-8")
    assert main(["--demo", "--config", str(path), "--profile", "quick",
                 "--decision", "A or B", "--option", "A", "--option", "B", "--json"]) == 0
    assert '"rounds": 1' in capsys.readouterr().out
