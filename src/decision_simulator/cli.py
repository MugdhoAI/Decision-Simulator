from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import anthropic

from decision_simulator import __version__
from decision_simulator.client import ClaudeClient
from decision_simulator.config import load_profile
from decision_simulator.debate import Debate
from decision_simulator.demo import DemoClient
from decision_simulator.estimate import estimate_run
from decision_simulator.interfaces import TextGenerator
from decision_simulator.persona import STANCES, build_personas
from decision_simulator.report import build_report, compare_reports, list_reports, load_report, write_html_report, write_markdown_report, write_report
from decision_simulator.validation import clean_context, validate_decision, validate_options

MAX_ROUNDS = 10


def prompt(text: str) -> str:
    return input(f"{text}\n> ").strip()


def collect_inputs() -> tuple[str, list[str], str]:
    decision = validate_decision(prompt("What decision are you wrestling with?"))
    options: list[str] = []
    print("\nList the choices you're weighing (at least 2). Type 'done' when finished.")
    while True:
        option = clean_context(prompt(f"Option {len(options) + 1} (or 'done')"))
        if option.lower() == "done":
            if len(options) >= 2:
                break
            print("Need at least 2 options before you can finish.")
            continue
        if not option:
            print("Option cannot be empty.")
            continue
        if option.casefold() in {existing.casefold() for existing in options}:
            print("Options must be distinct.")
            continue
        options.append(option)
    user_context = clean_context(prompt("\nAny context that matters (values, constraints, what you care about)?"))
    return decision, options, user_context


def run_simulation(
    decision: str,
    options: list[str],
    user_context: str,
    client: TextGenerator,
    *,
    rounds: int = 2,
    max_tokens: int = 600,
    stance: str = "balanced",
    synthesis: bool = False,
    seed_transcript: list[str] | None = None,
) -> list[str]:
    personas = build_personas(decision, options, user_context, stance=stance)
    return Debate(client, personas, decision).run(rounds=rounds, max_tokens=max_tokens, synthesis=synthesis, seed_transcript=seed_transcript)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Stress-test a decision by debating simulated future selves."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--decision", help="Decision to stress-test.")
    parser.add_argument("--option", action="append", dest="options", help="Decision option. Repeat for each option.")
    parser.add_argument("--context", default="", help="Background, values, and constraints. Use - to read from stdin.")
    parser.add_argument("--context-file", default=None, help="Read background context from a UTF-8 text file.")
    parser.add_argument("--rounds", type=int, default=2, help="Number of debate rounds (default: 2, max: 10).")
    parser.add_argument("--model", default=None, help="Model to use, overrides DECISION_SIMULATOR_MODEL.")
    parser.add_argument("--max-tokens", type=int, default=600, help="Max tokens per reply (default: 600).")
    parser.add_argument("--timeout", type=float, default=30.0, help="Seconds to wait for each model reply (default: 30).")
    parser.add_argument("--retries", type=int, default=2, help="Retries for transient model errors (default: 2).")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and print the prompts, without calling any model.")
    parser.add_argument("--demo", action="store_true", help="Run offline with deterministic demo replies, no API key needed.")
    parser.add_argument("--list-reports", metavar="DIR", help="List saved JSON reports in a folder and exit.")
    parser.add_argument("--show-report", metavar="PATH", help="Print a saved JSON report as Markdown and exit.")
    parser.add_argument("--estimate", action="store_true", help="Print call and token estimate before running.")
    parser.add_argument("--cost-per-1k-tokens", type=float, default=None, help="Your price per 1000 output tokens, used only for the estimate.")
    parser.add_argument("--max-cost", type=float, default=None, help="Refuse to run if the estimate at your rate exceeds this.")
    parser.add_argument("--stance", choices=sorted(STANCES), default="balanced", help="Persona stance preset.")
    parser.add_argument("--synthesis", action="store_true", help="Add a final synthesis round: agreements, disagreements, deciding questions.")
    parser.add_argument("--resume", metavar="PATH", help="Extend a saved JSON report with more rounds.")
    parser.add_argument("--extra-rounds", type=int, default=1, help="Rounds to add when resuming (default: 1).")
    parser.add_argument("--compare", nargs=2, metavar=("LEFT", "RIGHT"), help="Compare two saved JSON reports and exit.")
    parser.add_argument("--config", metavar="PATH", help="TOML config file with named profiles.")
    parser.add_argument("--profile", metavar="NAME", help="Profile name from --config. Explicit flags win.")
    parser.add_argument("--json", action="store_true", help="Print the completed report as JSON.")
    parser.add_argument("--output", type=str, help="Write the completed report to a local file (.json, .md or .html).")
    return parser


def main(argv: list[str] | None = None, client: TextGenerator | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.profile and not args.config:
        parser.error("--profile needs --config.")
    if args.config and args.profile:
        try:
            profile = load_profile(args.config, args.profile)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        given = {item.split("=", 1)[0] for item in (argv or [])}
        flag_for = {"rounds": "--rounds", "max_tokens": "--max-tokens",
                    "timeout": "--timeout", "retries": "--retries",
                    "stance": "--stance", "model": "--model"}
        for key, value in profile.items():
            if flag_for[key] not in given:
                setattr(args, key, value)

    if args.max_tokens < 1:
        parser.error("--max-tokens must be at least 1.")
    if args.timeout <= 0:
        parser.error("--timeout must be positive.")
    if args.retries < 0:
        parser.error("--retries cannot be negative.")
    if args.extra_rounds < 1 or args.extra_rounds > MAX_ROUNDS:
        parser.error(f"--extra-rounds must be between 1 and {MAX_ROUNDS}.")
    if args.rounds < 1 or args.rounds > MAX_ROUNDS:
        parser.error(f"--rounds must be between 1 and {MAX_ROUNDS}.")
    if args.context and args.context_file:
        parser.error("--context and --context-file cannot be used together.")
    if args.cost_per_1k_tokens is not None and args.cost_per_1k_tokens < 0:
        parser.error("--cost-per-1k-tokens cannot be negative.")
    if args.max_cost is not None and args.cost_per_1k_tokens is None:
        parser.error("--max-cost needs --cost-per-1k-tokens, pricing is not guessed.")
    if args.output and not args.output.lower().endswith((".json", ".md", ".html")):
        parser.error("--output must end in .json, .md or .html.")

    try:
        if args.compare:
            print(compare_reports(load_report(args.compare[0]), load_report(args.compare[1])), end="")
            return 0
        if args.list_reports:
            for path, saved in list_reports(args.list_reports):
                print(f"{saved.created_at}  {path.name}  {saved.decision}")
            return 0
        if args.show_report:
            print(load_report(args.show_report).to_markdown(), end="")
            return 0
        if args.resume:
            saved = load_report(args.resume)
            decision, options, user_context = saved.decision, saved.options, saved.user_context
            seed = list(saved.transcript)
            total_rounds = saved.rounds + args.extra_rounds
        elif args.decision is None and args.options is None:
            decision, options, user_context = collect_inputs()
            seed = None
            total_rounds = args.rounds
        elif args.decision is None or not args.options:
            parser.error("--decision and at least two --option values must be provided together.")
        else:
            seed = None
            total_rounds = args.rounds
            decision = validate_decision(args.decision)
            options = validate_options(args.options)
            user_context = args.context.strip()

        if args.context == "-":
            user_context = clean_context(sys.stdin.read())
        if args.context_file:
            user_context = clean_context(
                Path(args.context_file).read_text(encoding="utf-8")
            )
        estimate = estimate_run(len(options), args.extra_rounds if args.resume else args.rounds, args.max_tokens, args.cost_per_1k_tokens, extra_calls=1 if args.synthesis else 0)
        if args.estimate or args.max_cost is not None:
            print(estimate.describe())
        if args.max_cost is not None and (estimate.estimated_cost or 0) > args.max_cost:
            print("Error: estimated cost exceeds --max-cost, not running.", file=sys.stderr)
            return 1
        if args.dry_run:
            personas = build_personas(decision, options, user_context, stance=args.stance)
            print(f"Decision: {decision}")
            print(f"Rounds: {args.rounds}, max tokens per reply: {args.max_tokens}")
            for persona in personas:
                print(f"\n--- {persona.label} ---\n{persona.system_prompt}")
            return 0
        generator = client or (DemoClient() if args.demo else ClaudeClient(model=args.model, timeout=args.timeout, max_retries=args.retries))
        transcript = run_simulation(
            decision, options, user_context, generator, rounds=args.extra_rounds if args.resume else args.rounds, max_tokens=args.max_tokens, stance=args.stance, synthesis=args.synthesis, seed_transcript=seed
        )
        report = build_report(
            decision, options, user_context, total_rounds, transcript, __version__
        )

        if args.output:
            if args.output.lower().endswith(".html"):
                write_html_report(report, args.output)
            elif args.output.lower().endswith(".md"):
                write_markdown_report(report, args.output)
            else:
                write_report(report, args.output)
        if args.json:
            print(report.to_json(), end="")
        else:
            print("\n--- Debate ---\n")
            for line in transcript:
                print(line + "\n")
    except (ValueError, anthropic.APIError, OSError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C interrupts a prompt, and Ctrl+D (or piped stdin
        # running out) raises EOFError from the same input() call.
        # Both mean the user left mid-question, so cancel the same
        # way instead of dying with a traceback.
        print("\nCancelled.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
