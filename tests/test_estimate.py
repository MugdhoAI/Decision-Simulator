from decision_simulator.cli import main
from decision_simulator.estimate import estimate_run


def test_estimate_counts_calls_and_tokens():
    estimate = estimate_run(3, 2, 600)
    assert estimate.calls == 6
    assert estimate.max_output_tokens == 3600
    assert estimate.estimated_cost is None


def test_estimate_cost_uses_supplied_rate_only():
    assert estimate_run(2, 1, 500, cost_per_1k_tokens=0.01).estimated_cost == 0.01


def test_max_cost_guard_refuses_run(capsys):
    code = main(["--demo", "--decision", "A or B", "--option", "A", "--option", "B",
                 "--rounds", "2", "--max-tokens", "1000",
                 "--cost-per-1k-tokens", "1", "--max-cost", "0.5"])
    assert code == 1
    assert "exceeds --max-cost" in capsys.readouterr().err
