from __future__ import annotations

import re


class DemoClient:
    """Deterministic offline provider so the CLI works without an API key."""

    def generate(self, system_prompt: str, user_prompt: str, *, max_tokens: int = 600) -> str:
        if max_tokens < 1:
            raise ValueError("max_tokens must be positive.")
        choice = self._choice(system_prompt)
        if "synthesis" in user_prompt.lower():
            return (
                "Demo synthesis: the paths agree that the choice matters less than "
                "how fully it is lived, and they disagree on which cost is easier "
                "to carry. The deciding question is which regret you can explain "
                "to yourself in five years."
            )
        if "debate so far" in user_prompt.lower():
            return (
                f"Demo reply from the {choice} path: I hear the other futures, "
                "but living this choice taught me its costs are concrete and "
                "its rewards compound. I would still choose it, with eyes open."
            )
        return (
            f"Demo reply from the {choice} path: this future is workable and "
            "honest about its trade offs. The early months were hard, the "
            "skills and people it brought were real, and I would warn my past "
            "self to decide for reasons that still matter in five years."
        )

    @staticmethod
    def _choice(system_prompt: str) -> str:
        match = re.search(r"The choice you made was: (.+)", system_prompt)
        return match.group(1).strip() if match else "chosen"
