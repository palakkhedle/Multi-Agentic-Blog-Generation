import argparse
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
BACKEND_DIR = Path(__file__).parent
ROOT_DIR = BACKEND_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# ── Load .env (GROQ_API_KEY etc.) ────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    env_path = BACKEND_DIR.parent / ".env"
    load_dotenv(dotenv_path=env_path)
except ImportError:
    pass  # python-dotenv is optional; export env vars manually if needed

import os
from blogboard.config.settings import app_settings

import sentry_sdk
sentry_dsn = os.getenv("SENTRY_DSN")
if sentry_dsn:
    sentry_sdk.init(
        dsn=sentry_dsn,
        traces_sample_rate=1.0,
        _experiments={
            "continuous_profiling_auto_start": True,
        },
    )

# ── Import compiled graph ─────────────────────────────────────────────────────
from blogboard.graph.graph import graph


# ─────────────────────────────────────────────────────────────────────────────

def validate_settings(parser: argparse.ArgumentParser, dry_run: bool, ainews: bool) -> None:
    if dry_run:
        return

    required_settings = {
        "LLM__API_KEY": app_settings.llm.API_KEY,
        "R2__ACCOUNT_ID": app_settings.r2.ACCOUNT_ID,
        "R2__ACCESS_KEY_ID": app_settings.r2.ACCESS_KEY_ID,
        "R2__SECRET_ACCESS_KEY": app_settings.r2.SECRET_ACCESS_KEY,
        "R2__BUCKET_NAME": app_settings.r2.BUCKET_NAME,
    }
    if ainews:
        required_settings.update({
            "CONTENT__TAVILY_API_KEY": app_settings.content.TAVILY_API_KEY,
            "CONTENT__GUARDIAN_API_KEY": app_settings.content.GUARDIAN_API_KEY,
        })

    missing = [name for name, value in required_settings.items() if not value.strip()]
    if missing:
        parser.error(
            "Missing required settings: "
            + ", ".join(missing)
            + ". Set them in .env or the process environment."
        )


def today_ist() -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist).strftime("%Y-%m-%d")


def main():
    parser = argparse.ArgumentParser(
        description="BlogBoard LangGraph Article Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples
--------
  # Generate today's article (IST):
  uv run python -m blogboard.run

  # Generate for a specific date:
  uv run python -m blogboard.run --date 2026-03-07

  # Dry run — no API calls, R2 access, or file writes:
  uv run python -m blogboard.run --dry-run

  # Generate an AI news article:
  uv run python -m blogboard.run --ainews
        """,
    )
    parser.add_argument(
        "--date", type=str, default=None,
        help="Target date in YYYY-MM-DD format (default: today in IST)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview mode: skip API calls, R2 access, and file writes",
    )
    parser.add_argument(
        "--ainews", action="store_true",
        help="Run the AI News gathering and generation graph",
    )
    args = parser.parse_args()

    date_str = args.date or today_ist()
    dry_run  = args.dry_run
    run_ainews = args.ainews
    validate_settings(parser, dry_run, run_ainews)

    # ── Banner ────────────────────────────────────────────────────────────────
    print(f"\n{'='*55}")
    print(f"  BlogBoard — LangGraph Article Generator")
    print(f"  Date    : {date_str}")
    print(f"  Dry run : {dry_run}")
    print(f"{'='*55}")

    # ── Build initial state and invoke the graph ──────────────────────────────
    initial_state = {
        "date":    date_str,
        "dry_run": dry_run,
    }
    
    if run_ainews:
        initial_state["domain"] = "ainews"

    config = {"configurable": {"thread_id": "blogboard-1"}}
    # The single compiled graph is smart enough to route to NewsAgent if domain=='ainews'
    final_state = graph.invoke(initial_state, config=config)

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"\n{'='*55}")
    if dry_run:
        print(f"  [DRY RUN] Pipeline completed — no files were written.")
        domain = final_state.get("domain", "?")
        topic  = final_state.get("topic", "?")
        slug   = final_state.get("slug", "?")
        print(f"  Chosen Domain : {domain}")
        print(f"  Chosen Topic  : {topic}")
        print(f"  Would have generated:")
        print(f"    -> blogs/{domain}/{slug}.md")
        print(f"    -> blogs/{domain}/articles.json")
    else:
        domain    = final_state.get("domain", "?")
        title     = final_state.get("title", "?")
        md_path   = final_state.get("md_path", "?")
        read_time = final_state.get("read_time", "?")
        print(f"  🎉 Done!  Article generated successfully.")
        print(f"  Title     : {title}")
        print(f"  Domain    : {domain}")
        print(f"  Read time : {read_time}")
        print(f"  File      : {md_path}")
    print(f"{'='*55}\n")


if __name__ == "__main__":
    main()
