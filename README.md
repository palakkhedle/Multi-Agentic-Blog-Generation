# BlogBoard — Autonomous AI Article Generator

BlogBoard generates AI and machine-learning articles with LangGraph and Groq. Generated Markdown and article indexes are stored in Cloudflare R2 and served by the static frontend in `blogboard/web/`.

## Requirements

- Python 3.13 or newer
- [uv](https://docs.astral.sh/uv/)
- Cloudflare R2 credentials and a public bucket URL
- A Groq API key
- Tavily and Guardian API keys for AI news research

## Local setup

1. Install `uv` if it is not already available:

   ```bash
   # macOS / Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Clone the repository and enter its root directory:

   ```bash
   git clone https://github.com/KalyanM45/BlogBoard-AI-Blog-Generator.git
   cd BlogBoard-AI-Blog-Generator
   ```

3. Install the project dependencies. `uv sync` creates `.venv`, installs the dependencies declared in `pyproject.toml`, and refreshes `uv.lock` if it is out of date:

   ```bash
   uv sync
   ```

4. Create and configure the backend environment file:

   ```bash
   cp .env.example .env
   ```

   Fill in the Groq and Cloudflare R2 values for article generation. Add Tavily and Guardian keys for AI news. Opik and Sentry settings are optional; Unsplash is currently unused. You can run `--dry-run` without `.env` or API credentials.

5. Run the article pipeline:

   ```bash
   # Generate a tutorial article for the least recently updated category
   uv run python -m blogboard.run

   # Generate an AI news article
   uv run python -m blogboard.run --ainews

   # Select an article date
   uv run python -m blogboard.run --date 2026-03-07
   ```

   `--dry-run` previews the graph without calling the LLM or writing article files:

   ```bash
   uv run python -m blogboard.run --dry-run
   ```

## Frontend

The static site is in `blogboard/web/`. Its `js/config.js` sets the public Cloudflare R2 URL. If you need a local config, copy `blogboard/web/js/config.js.example` to `blogboard/web/js/config.js` and set `R2_PUBLIC_URL`.

Serve the site from the repository root:

```bash
python3 -m http.server 8000 --directory blogboard/web
```

Then open <http://localhost:8000>. Article indexes and Markdown files are fetched from the configured public R2 bucket.

## Scheduled publishing

`.github/workflows/publish.yml` runs daily at 08:00 India Standard Time. Monday through Saturday it generates a tutorial article; Sunday it generates an AI news article. The workflow can also be started manually with an optional date and article type.

Configure these GitHub Actions repository secrets:

- `LLM__API_KEY`
- `R2__ACCOUNT_ID`
- `R2__ACCESS_KEY_ID`
- `R2__SECRET_ACCESS_KEY`
- `R2__BUCKET_NAME`
- `CONTENT__TAVILY_API_KEY`
- `CONTENT__GUARDIAN_API_KEY`
- `CONTENT__UNSPLASH_API_KEY` (may be empty; currently unused)

`OPIK_API_KEY` and `SENTRY_DSN` are optional.
