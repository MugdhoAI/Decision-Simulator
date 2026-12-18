# Changelog

## 0.12.0

- Add offline `--demo` provider and `--dry-run` prompt preview.
- Read context from stdin with `--context -`.
- List, show, compare and resume saved reports.
- Add escaped HTML report export and transcript word count with reading time.
- Add token estimate with user-supplied rate and `--max-cost` guard.
- Add persona stance presets, final synthesis round and TOML config profiles.

## 0.11.0

- Add `--retries` and `--context-file` options.
- Cap a debate at eight options and collapse whitespace in interactive answers.
- Load a saved report back with `DebateReport.from_json`.
- Drop blank text blocks from model replies, show turn counts in Markdown reports, and note empty transcripts.
- Tell each persona which other choices were on the table.
- Add SECURITY.md.

## 0.10.0

- Add a `--timeout` option to control how long each model reply may take.
- Collapse repeated whitespace in decisions, options, and context.
- Say "none given" in persona prompts when no context is provided.
- List options as bullets in Markdown reports, so options containing commas stay readable.

## 0.9.0

- Add `--model` and `--max-tokens` options.
- Cap `--rounds` at 10 and validate it before prompting.
- Write Markdown reports when `--output` ends in `.md`, and reject other extensions.
