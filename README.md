# autoscrape

A self-modifying, autonomous research repo for web scraping with [Playwright](https://playwright.dev/python/) — inspired by [karpathy/autoresearch](https://github.com/karpathy/autoresearch).

The idea: give an AI agent a small but real Playwright scraping task and let it experiment autonomously. It edits the scraper, runs an evaluation against a local dynamic target, checks if the F1 score improved, keeps or discards the change, and repeats. You wake up to a log of experiments and (hopefully) a better scraper.

## How it works

The repo is deliberately tiny and has only a few files that matter:

- **`server.py`** — the fixed local web target. It serves a dynamic product catalog with randomized CSS classes, a cookie-consent modal, and lazy-loaded products. **Do not modify.**
- **`evaluate.py`** — the fixed evaluation harness. It starts the server, runs the scraper, and computes precision/recall/F1 against ground truth. **Do not modify.**
- **`scraper.py`** — the single file the agent edits. It contains the Playwright scraping logic and must keep the CLI contract `--url` + `--output`. **This file is edited and iterated on by the agent.**
- **`program.md`** — baseline instructions for the agent. **This file is edited and iterated on by the human.**

By design, the target is local and deterministic, so every experiment is directly comparable. The primary metric is **F1 score** against the ground-truth product catalog — higher is better.

## Quick start

**Requirements:** Python 3.10+.

```bash
# 1. Install dependencies
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

# 2. Inspect the target manually (optional)
python server.py --port 5000
# Open http://localhost:5000 in a browser

# 3. Run the baseline experiment
python evaluate.py
```

If the baseline runs and prints an F1 score, your setup is working and you can go into autonomous research mode.

## Running the agent

Spin up your favorite coding agent in this repo (with permission to edit files and run shell commands), then prompt something like:

```
Hi, have a look at program.md and let's kick off a new scraping experiment! Let's do the setup first.
```

The `program.md` file is a lightweight "skill" that tells the agent how to set up the branch, run experiments, log results, and keep/discard changes.

## Project structure

```
server.py       — local scraping target (read-only)
evaluate.py     — evaluation harness (read-only)
scraper.py      — Playwright scraper (agent modifies this)
program.md      — agent instructions
requirements.txt— dependencies
results.tsv     — experiment log (created during setup, not committed)
run.log         — per-run output (created during experiments, not committed)
```

## Design choices

- **Single file to modify.** The agent only touches `scraper.py`. This keeps the scope manageable and diffs reviewable.
- **Local, deterministic target.** The Flask server uses a fixed product catalog but randomizes CSS classes per request, so the agent must write robust selectors instead of brittle class names.
- **Lazy-loaded content.** Only the first page of products is in the initial HTML; the rest arrive via the "Load more" button, rewarding agents that handle dynamic content.
- **Primary metric: F1 score.** Higher is better. `evaluate.py` also reports precision, recall, field-level accuracy, and wall-clock duration.
- **No new dependencies.** The agent must work with the packages already listed in `requirements.txt`.

## Extending the repo

The target is intentionally simple. To make the research harder or more realistic, you can edit `server.py` (it is read-only to the agent, not to you) to add:

- Pagination instead of/in addition to lazy load.
- Login/session cookies.
- Rate limiting or request throttling.
- CAPTCHA-like challenges.
- JavaScript-rendered details that appear only after interaction.

Just keep the `/ground_truth` endpoint intact so `evaluate.py` can score the scraper.

## License

MIT
