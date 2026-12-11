# Changelog

## 0.10.0

- Add a `--timeout` option to control how long each model reply may take.
- Collapse repeated whitespace in decisions, options, and context.
- Say "none given" in persona prompts when no context is provided.
- List options as bullets in Markdown reports, so options containing commas stay readable.

## 0.9.0

- Add `--model` and `--max-tokens` options.
- Cap `--rounds` at 10 and validate it before prompting.
- Write Markdown reports when `--output` ends in `.md`, and reject other extensions.
