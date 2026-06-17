# Scraping Goal-Setting Guide

This document is a lightweight process for **defining a scraping job together with the user** before writing any code. Use it whenever the user asks to scrape a real website (e.g., OLX, apartments, products, jobs).

## Before scraping: agree on the goal

Do not start writing the scraper until you and the user have agreed on the items below. Treat this as a short requirements-gathering conversation.

### 1. Target

- **URL(s)**: Which exact page(s) should be scraped?
- **Scope**: Single page, paginated listing, detail pages, or a full site crawl?
- **Filters**: Should the results be filtered (e.g., only rentals, only Wrocław, only price < X)?
- **Geography / language**: Any locale-specific issues?

### 2. Data fields

List every field the user wants extracted. For each field, note whether it is:

- Visible on the listing card,
- Only on the detail page,
- Computed / derived (e.g., price per m²).

Example fields for an OLX apartment listing:

| Field | Source | Notes |
|-------|--------|-------|
| title | listing card | required |
| price | listing card | parse numeric value |
| currency | listing card | usually "zł" |
| size_m2 | listing card | parse "m²" text |
| location | listing card | district + city |
| date_posted | listing card | free text |
| link | listing card | absolute URL |
| negotiable | listing card | "do negocjacji" |
| description | detail page | if needed |
| phone | detail page | usually requires interaction |

### 3. Volume and limits

- **How many records?** All available, first N pages, or a sample?
- **Max pages**: A safe default (e.g., 5) before running a full scrape.
- **Rate limiting**: Minimum delay between page loads (default: 1.5 s).
- **Timeout**: Maximum time per scrape (default: 5 min).

### 4. Output

- **Format**: JSON, CSV, TSV, or plain text?
- **File name**: Default or user-specified?
- **Encoding**: UTF-8.
- **Deduplication**: By URL, by title + price + location, or none?
- **File location**: Put scrapers and outputs in the `scrapers` folder unless users points to a different location. Create the folder if it doesn't exist

### 5. Legal / ethical guardrails

Read the site’s `robots.txt` and remind the user of relevant risks:

- Does the site prohibit scraping in its Terms of Service?
- Is there a public API that should be used instead?
- Are there personal data concerns (names, phones, emails)?
- Is the data copyrighted?

Recommendation: prefer public APIs, official feeds, or small-volume research scraping with explicit user consent.

### 6. Success criteria

How will we know the scrape worked? Examples:

- N records extracted with all required fields non-null.
- No duplicates.
- A spot-check of 10 random records matches the live site.
- Output file loads correctly.

## Execution workflow

Once the goal is agreed, follow these steps:

1. **Inspect the target**
   - Use Playwright to fetch the page headlessly.
   - Save a sample HTML if useful.
   - Identify stable selectors (prefer `data-testid`, semantic tags, or structural selectors; avoid randomized CSS classes).

2. **Build a minimal scraper**
   - Create or update `scraper.py` / a dedicated script.
   - Handle cookies, modals, lazy loading, and pagination.
   - Add robust parsing with fallbacks.

3. **Test on a small sample**
   - Run with `--max-pages 1` or `--max-pages 3`.
   - Verify fields, duplicates, and data quality.

4. **Run the full scrape**
   - Use reasonable delays.
   - Save output to the agreed file.

5. **Validate and summarize**
   - Print record count, missing-field counts, price/size stats, and top categories.
   - Offer to export to CSV or refine fields.

## Example prompt flow

> User: "Scrape flats to rent from OLX in Wrocław."

Agent should respond with something like:

> OK. To define the job, please confirm:
> 1. **Target**: OLX rent category `https://www.olx.pl/nieruchomosci/mieszkania/wynajem/wroclaw/` (the URL you gave is rent + sale mixed).
> 2. **Fields**: title, price, size, location, date, link. Anything else?
> 3. **Volume**: all available pages (~1,000 listings) or a sample?
> 4. **Output**: JSON file `olx_rentals.json`?
> 5. **Risk**: OLX ToS likely prohibits scraping; is this for personal research?

After the user confirms, proceed with the workflow above.

## Files in this repo

- `server.py` — local scraping target for experiments (read-only for the agent).
- `evaluate.py` — local evaluation harness (read-only for the agent).
- `scraper.py` — default Playwright scraper; modify for local experiments.
- For real-world targets, prefer creating a dedicated script (e.g., `olx_scraper.py`) so the experiment files stay untouched.
