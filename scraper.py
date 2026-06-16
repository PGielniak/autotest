#!/usr/bin/env python3
"""
scraper.py — Playwright-based scraper for the Acme Scraping Challenge.

THIS IS THE FILE THE AUTONOMOUS AGENT EDITS.
Everything else (server.py, evaluate.py) is read-only.

Run directly:
    python scraper.py --url http://localhost:5000 --output output.json
"""
import argparse
import json
import re
import sys

from playwright.sync_api import sync_playwright, TimeoutError as PwTimeout


def scrape(url: str, output: str | None = None) -> list[dict]:
    """Scrape product records from the target URL."""
    records: list[dict] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        try:
            print(f"Navigating to {url}...", file=sys.stderr)
            page.goto(url, timeout=30000)
            try:
                page.wait_for_load_state("domcontentloaded", timeout=10000)
            except PwTimeout:
                print("WARNING: load timeout, continuing anyway", file=sys.stderr)

            # Baseline: click "Load more" a few times to load extra products.
            for attempt in range(10):
                try:
                    btn = page.locator("#load-more")
                    if btn.count() == 0:
                        break
                    if not (btn.is_visible(timeout=2000) and btn.is_enabled(timeout=2000)):
                        break
                    btn.click(timeout=5000)
                    page.wait_for_timeout(500)
                except Exception as e:
                    print(f"DEBUG: load-more stopped at attempt {attempt}: {e}", file=sys.stderr)
                    break

            # Extract records from every <article> card.
            articles = page.locator("article").all()
            print(f"DEBUG: found {len(articles)} article elements", file=sys.stderr)

            for article in articles:
                try:
                    text = (article.text_content() or "").strip()
                    if not text:
                        continue

                    # Product name is the card heading.
                    name = ""
                    try:
                        name = article.locator("h2").first.text_content(timeout=2000).strip()
                    except Exception:
                        pass
                    if not name:
                        continue

                    # Price: look for a dollar amount.
                    price_match = re.search(r"\$([0-9]+\.[0-9]{2})", text)
                    price = float(price_match.group(1)) if price_match else None

                    # Category: look for the category label.
                    category = None
                    cat_match = re.search(r"Category:\s*([^\n]+)", text)
                    if cat_match:
                        category = cat_match.group(1).strip()

                    # Availability.
                    available = "in stock" in text.lower()

                    # Rating.
                    rating_match = re.search(r"Rating:\s*([0-9]+(?:\.[0-9]+)?)", text)
                    rating = float(rating_match.group(1)) if rating_match else None

                    records.append({
                        "name": name,
                        "price": price,
                        "category": category,
                        "available": available,
                        "rating": rating,
                    })
                except Exception as e:
                    print(f"DEBUG: failed to parse article: {e}", file=sys.stderr)
                    continue

        finally:
            browser.close()

    if output:
        with open(output, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)
    else:
        print(json.dumps(records, indent=2))

    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape the Acme product catalog")
    parser.add_argument("--url", default="http://localhost:5000", help="Target URL")
    parser.add_argument("--output", default=None, help="Optional JSON output file")
    args = parser.parse_args()
    scrape(args.url, args.output)
