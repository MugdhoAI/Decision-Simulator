# Security

Decision Simulator runs locally. Live simulations send your decision,
options, and context to Anthropic using your own API key. Saved reports
stay on your machine and are never uploaded by this tool.

## API keys

- Set `ANTHROPIC_API_KEY` in your environment. Never commit a key to
  this repository or paste one into a report, issue, or pull request.
- If a key is exposed, revoke it in the Anthropic console and create a
  new one. Removing it from a later commit is not enough.

## Reporting a problem

Open a GitHub issue describing the problem without including any API
key, private decision text, or saved report contents. For anything
sensitive, contact the maintainer through GitHub first and share
details only after agreeing on a private channel.
