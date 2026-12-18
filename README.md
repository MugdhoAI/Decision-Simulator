# Decision Simulator

Decision Simulator stress tests a real choice by staging a debate between several simulated future versions of you.

Each future self represents a different option, argues from that path, and responds to the other paths. The result is a structured debate that helps expose trade offs, assumptions, and possible consequences before making a decision.

The application runs locally as a Python CLI. Live simulations send prompts to Anthropic. Saved reports remain local and are not uploaded to a remote storage service.

## Install

Requires Python 3.10 or newer.

```bash
git clone https://github.com/MugdhoAI/Decision-Simulator.git
cd Decision-Simulator
python -m pip install -e .
```

Set `ANTHROPIC_API_KEY` before running a live simulation. No key handy? `--demo` runs offline with deterministic demo replies, and `--dry-run` prints the exact prompts without calling any model.

## Run a simulation

Interactive mode:

```bash
decision-simulator
```

Scriptable mode:

```bash
decision-simulator --decision "Study abroad or stay" --option "Study abroad" --option "Stay" --context "I care about education, family, and building a startup" --rounds 2
```

Generate a machine readable report:

```bash
decision-simulator --decision "Study or work" --option "Study" --option "Work" --json
```

Save a report locally:

```bash
decision-simulator --decision "Study or work" --option "Study" --option "Work" --output reports/debate.json
```

Use a `.md` output path for a readable Markdown report instead of JSON:

```bash
decision-simulator --decision "Study or work" --option "Study" --option "Work" --output reports/debate.md
```

Reports contain the decision, options, context, round count, transcript, creation time, and application version.

## Options

```bash
decision-simulator --decision "Study or work" --option "Study" --option "Work" --rounds 3 --model claude-opus-4-5 --max-tokens 900 --timeout 60
```

- `--rounds`: number of debate rounds, 1 to 10 (default: 2). Rounds are validated before any prompting, so a bad value fails fast instead of after the interactive questions.
- `--model`: model to use for this run, overrides the `DECISION_SIMULATOR_MODEL` environment variable.
- `--max-tokens`: max tokens per reply (default: 600).
- `--timeout`: seconds to wait for each model reply (default: 30). Must be positive.
- `--retries`: retries for transient model errors such as connection failures and rate limits (default: 2). Cannot be negative.
- `--context-file`: read background context from a UTF-8 text file instead of `--context`. The two cannot be combined. `--context -` reads context from stdin.
- `--demo`: offline deterministic replies, no API key needed.
- `--dry-run`: validate inputs and print prompts, zero model calls.
- `--stance`: persona preset, balanced, cautious, ambitious, pragmatic or values-first.
- `--synthesis`: final round naming agreements, disagreements and deciding questions.
- `--estimate`, `--cost-per-1k-tokens`, `--max-cost`: print call and token estimate. Cost uses only a rate you supply, pricing is never guessed, and `--max-cost` refuses runs over budget.
- `--list-reports DIR`, `--show-report PATH`, `--compare LEFT RIGHT`: browse and compare saved JSON reports. Corrupt files are skipped when listing.
- `--resume PATH --extra-rounds N`: extend a saved debate with more rounds.
- `--config PATH --profile NAME`: TOML profiles with model, rounds, max_tokens, timeout, retries and stance. Explicit flags win over profile values.
- `--output` accepts `.json`, `.md` and `.html`. HTML reports are self-contained with all text escaped. Reports include transcript word count and rough reading time.

A debate takes 2 to 8 options. Each persona is told which other choices were on the table, and Markdown reports include the turn count.

Repeated whitespace in the decision, options, and context is collapsed before the debate starts, so pasted text with stray line breaks reads cleanly in prompts and reports.

## How it works

The application separates the debate engine from the model provider.

1. The CLI validates the decision and options.
2. Each option is represented as a different future perspective.
3. The model generates arguments for each perspective.
4. The perspectives respond to the competing paths.
5. The completed debate can be printed or saved as JSON.

This keeps the core decision flow independent from the model adapter and makes the application easier to test.

## Tests

Install the development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Run the tests:

```bash
python -m pytest
```

The test suite uses fake clients and mocks, so it does not require an Anthropic API key.

## Security

Never commit API keys or other secrets.

See `SECURITY.md` for reporting guidance.

## License

MIT

## Author

Mugdho (All Asmaul Husnain)

GitHub: https://github.com/MugdhoAI
