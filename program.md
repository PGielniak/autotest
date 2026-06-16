# autoscrape

This is an experiment to have an LLM do its own web-scraping research.

## Setup

To set up a new experiment, work with the user to:

1. **Agree on a run tag**: propose a tag based on today's date (e.g. `jun16`). The branch `autoscrape/<tag>` must not already exist — this is a fresh run.
2. **Create the branch**: `git checkout -b autoscrape/<tag>` from current master.
3. **Read the in-scope files**: The repo is small. Read these files for full context:
   - `README.md` — repository context.
   - `server.py` — the fixed local scraping target. Do not modify.
   - `evaluate.py` — the fixed evaluation harness. Do not modify.
   - `scraper.py` — the file you modify. Your Playwright scraping code lives here.
4. **Verify dependencies**: Make sure `playwright`, `flask`, and `requests` are installed. If not, tell the human to run:
   - `pip install -r requirements.txt`
   - `playwright install chromium`
5. **Initialize results.tsv**: Create `results.tsv` with just the header row. The baseline will be recorded after the first run.
   ```
   commit	f1	precision	recall	fields_accuracy	duration_seconds	status	description
   ```
6. **Confirm and go**: Confirm setup looks good.

Once you get confirmation, kick off the experimentation.

## Experimentation

Each experiment runs against the local Flask target served by `server.py`. The scraping script runs via `evaluate.py`, which starts the server, invokes `scraper.py`, and computes metrics.

**What you CAN do:**
- Modify `scraper.py` — this is the only file you edit. Everything is fair game: selectors, waiting strategies, modal handling, pagination handling, parsing logic, headless settings, request interceptors, etc.
- You MUST keep the CLI contract intact: `python scraper.py --url <URL> --output <FILE>` must write a JSON array of records to `<FILE>`. `evaluate.py` depends on this.

**What you CANNOT do:**
- Modify `server.py`. It is read-only. It contains the target website and the ground truth.
- Modify `evaluate.py`. It is read-only. It contains the metric computation.
- Install new packages or add dependencies. You can only use what's already in `requirements.txt`.
- Modify the evaluation metric. The F1 score against ground truth is the ground truth metric.
- Cheat by calling `/ground_truth` from the scraper. You must extract data from the rendered page using Playwright.

**The goal is simple: get the highest F1 score.** Since the target is local and deterministic, experiments are directly comparable. Aim to extract all 30 products with every field correct.

**Duration** is a soft constraint. Some increase is acceptable for meaningful F1 gains, but a scraper should not take dramatically longer than the baseline.

**Simplicity criterion**: All else being equal, simpler is better. A small improvement that adds ugly complexity is not worth it. Conversely, removing something and getting equal or better results is a great outcome. When evaluating whether to keep a change, weigh the complexity cost against the improvement magnitude.

**The first run**: Your very first run should always establish the baseline, so run `evaluate.py` as is.

## Output format

Once `evaluate.py` finishes it prints a summary like this:

```
---
f1: 0.650000
precision: 0.700000
recall: 0.607843
fields_accuracy: 0.825000
duration_seconds: 1.234
status: ok
```

You can extract the key metrics from the log file:

```
grep "^f1:\|^status:" run.log
```

## Logging results

When an experiment is done, log it to `results.tsv` (tab-separated, NOT comma-separated — tabs are safer for free-text descriptions).

The TSV has a header row and 8 columns:

```
commit	f1	precision	recall	fields_accuracy	duration_seconds	status	description
```

1. git commit hash (short, 7 chars)
2. F1 score (e.g. `0.650000`) — use `0.000000` for crashes
3. precision (e.g. `0.700000`) — use `0.000000` for crashes
4. recall (e.g. `0.607843`) — use `0.000000` for crashes
5. fields_accuracy (e.g. `0.825000`) — use `0.000000` for crashes
6. duration in seconds (e.g. `1.234`) — use `0.000` for crashes
7. status: `keep`, `discard`, or `crash`
8. short text description of what this experiment tried

Example:

```
commit	f1	precision	recall	fields_accuracy	duration_seconds	status	description
a1b2c3d	0.500000	0.550000	0.458333	0.700000	1.200	keep	baseline
b2c3d4e	0.750000	0.800000	0.705882	0.900000	1.500	keep	click load-more until disabled
c3d4e5f	0.400000	0.450000	0.360000	0.600000	0.900	discard	switch to CSS class selectors
d4e5f6g	0.000000	0.000000	0.000000	0.000000	0.000	crash	wait for networkidle timeout
```

## The experiment loop

The experiment runs on a dedicated branch (e.g. `autoscrape/jun16` or `autoscrape/jun16-agent0`).

LOOP FOREVER:

1. Look at the git state: the current branch/commit you're on.
2. Tune `scraper.py` with an experimental idea by directly hacking the code.
3. `git commit` the change.
4. Run the experiment: `python evaluate.py > run.log 2>&1` (redirect everything — do NOT use `tee` or let output flood your context).
5. Read out the results: `grep "^f1:\|^status:" run.log`.
6. If the grep output is empty or status is `crash`, the run crashed. Run `tail -n 50 run.log` to read the traceback and attempt a fix. If you can't get things to work after more than a few attempts, give up on that idea.
7. Record the results in `results.tsv` (NOTE: do not commit the `results.tsv` file, leave it untracked by git).
8. If F1 improved, you "advance" the branch, keeping the git commit.
9. If F1 is equal or worse, you `git reset --hard` back to where you started.

The idea is that you are a completely autonomous scraping researcher trying things out. If they work, keep. If they don't, discard. And you're advancing the branch so that you can iterate. If you feel like you're getting stuck, you can rewind but you should probably do this very very sparingly (if ever).

**Timeout**: Each experiment should take well under a minute. If a run exceeds 2 minutes, kill it and treat it as a failure (discard and revert).

**Crashes**: If a run crashes (timeout, bug, etc.), use your judgment: If it's something dumb and easy to fix (e.g. a typo, a missing import), fix it and re-run. If the idea itself is fundamentally broken, just skip it, log `crash` as the status in the tsv, and move on.

**NEVER STOP**: Once the experiment loop has begun (after the initial setup), do NOT pause to ask the human if you should continue. Do NOT ask "should I keep going?" or "is this a good stopping point?". The human might be asleep, or gone from a computer and expects you to continue working *indefinitely* until you are manually stopped. You are autonomous. If you run out of ideas, think harder — re-read `server.py` and `scraper.py`, inspect the DOM with different selectors, try more robust waiting, try combining previous near-misses, try more radical parsing strategies. The loop runs until the human interrupts you, period.

As an example use case, a user might leave you running while they sleep. If each experiment takes ~30 seconds, you can run ~100 experiments over the course of an average sleep. The user then wakes up to a log of scraping experiments, all completed by you while they slept!
