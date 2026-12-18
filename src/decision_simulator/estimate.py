from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Estimate:
    """Rough run size estimate. Pricing is never invented here."""

    calls: int
    max_output_tokens: int
    estimated_cost: float | None

    def describe(self) -> str:
        text = (
            f"Estimate: {self.calls} model calls, up to "
            f"{self.max_output_tokens} output tokens."
        )
        if self.estimated_cost is None:
            return text + " No cost shown, pass --cost-per-1k-tokens with your rate."
        return text + f" Estimated cost at your rate: {self.estimated_cost:.4f}."


def estimate_run(options: int, rounds: int, max_tokens: int,
                 cost_per_1k_tokens: float | None = None,
                 extra_calls: int = 0) -> Estimate:
    if options < 1 or rounds < 1 or max_tokens < 1:
        raise ValueError("options, rounds and max_tokens must be positive.")
    if cost_per_1k_tokens is not None and cost_per_1k_tokens < 0:
        raise ValueError("cost_per_1k_tokens cannot be negative.")
    calls = options * rounds + extra_calls
    tokens = calls * max_tokens
    cost = None if cost_per_1k_tokens is None else tokens / 1000 * cost_per_1k_tokens
    return Estimate(calls=calls, max_output_tokens=tokens, estimated_cost=cost)
