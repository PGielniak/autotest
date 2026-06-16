#!/usr/bin/env python3
"""
server.py — Local web scraping target (read-only).

Serves a dynamic product catalog. The HTML uses randomized class names on every
request so scrapers can't hard-code CSS selectors. Some products are only loaded
after clicking "Load more".

Run directly for manual inspection:
    python server.py --port 5000
"""
import argparse
import random
import time
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PRODUCT_COUNT = 30
PAGE_SIZE = 10

ADJECTIVES = [
    "Wireless", "Ergonomic", "Smart", "Portable", "Premium", "Compact",
    "Industrial", "Mini", "Pro", "Ultra", "Vintage", "Digital", "Mechanical",
    "Flexible", "Heavy-Duty", "Lightweight", "RGB", "Solar", "Magnetic",
]
NOUNS = [
    "Keyboard", "Mouse", "Monitor", "Headset", "Webcam", "Hub", "Dock",
    "Router", "Speaker", "Microphone", "Charger", "Battery", "Stand",
    "Cable", "Adapter", "Controller", "Tablet", "Printer", "Scanner",
]
CATEGORIES = ["Electronics", "Accessories", "Peripherals", "Office", "Gaming"]

PRODUCTS = []


def _random_class(prefix: str) -> str:
    """Generate a randomized CSS class name that changes on every request."""
    return f"{prefix}-{random.randbytes(5).hex()}"


def _random_js_class(prefix: str) -> str:
    """Return a JS expression that builds a random class name in the browser."""
    return f"'{prefix}-' + Math.random().toString(36).slice(2)"


def _init_products():
    """Create a deterministic catalog."""
    global PRODUCTS
    random.seed(42)
    seen = set()
    while len(PRODUCTS) < PRODUCT_COUNT:
        name = f"{random.choice(ADJECTIVES)} {random.choice(NOUNS)}"
        if name in seen:
            continue
        seen.add(name)
        PRODUCTS.append({
            "id": len(PRODUCTS) + 1,
            "name": name,
            "price": round(random.uniform(9.99, 299.99), 2),
            "category": random.choice(CATEGORIES),
            "available": random.random() > 0.25,
            "rating": round(random.uniform(1.0, 5.0), 1),
        })


_init_products()


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

INDEX_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Acme Scraping Challenge</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 2rem; }
    h1 { color: #333; }
    article { border: 1px solid #ddd; border-radius: 8px; padding: 1rem; margin: 1rem 0; }
    button { padding: 0.6rem 1.2rem; font-size: 1rem; }
    #cookie-overlay {
      position: fixed; inset: 0; background: rgba(0,0,0,0.5); z-index: 1000;
      display: flex; align-items: center; justify-content: center;
    }
    #cookie-modal {
      background: white; padding: 2rem; border-radius: 8px; max-width: 400px;
      box-shadow: 0 4px 20px rgba(0,0,0,0.2);
    }
  </style>
</head>
<body>
  <div id="cookie-overlay">
    <div id="cookie-modal">
      <h2>Cookie consent</h2>
      <p>This site uses cookies to make scraping more interesting.</p>
      <button id="accept-cookies" onclick="document.getElementById('cookie-overlay').style.display='none'">Accept & Continue</button>
    </div>
  </div>
  <main>
    <h1>Acme Scraping Challenge</h1>
    <p>Extract every product. The class names change on every page load.</p>
    <section id="catalog">
      {% for p in products %}
      <article class="{{ random_class('card') }}">
        <h2 class="{{ random_class('name') }}">{{ p.name }}</h2>
        <p class="{{ random_class('price') }}">${{ "%.2f"|format(p.price) }}</p>
        <p class="{{ random_class('category') }}">{{ p.category }}</p>
        <p class="{{ random_class('stock') }}" data-available="{{ p.available|string|lower }}">
          {% if p.available %}In stock{% else %}Out of stock{% endif %}
        </p>
        <p class="{{ random_class('rating') }}">Rating: {{ p.rating }}</p>
      </article>
      {% endfor %}
    </section>
    <button id="load-more" {% if not has_more %}disabled{% endif %} onclick="loadMore()">
      {% if has_more %}Load more{% else %}No more products{% endif %}
    </button>
  </main>
  <script>
    let offset = {{ products|length }};
    async function loadMore() {
      const btn = document.getElementById('load-more');
      btn.disabled = true;
      const res = await fetch('/api/products?offset=' + offset + '&limit={{ page_size }}');
      const data = await res.json();
      const catalog = document.getElementById('catalog');
      data.products.forEach(p => {
        const article = document.createElement('article');
        article.className = {{ random_js_class('card') | safe }};
        article.innerHTML = `
          <h2 class="${ {{ random_js_class('name') | safe }} }">${p.name}</h2>
          <p class="${ {{ random_js_class('price') | safe }} }">$${p.price.toFixed(2)}</p>
          <p class="${ {{ random_js_class('category') | safe }} }">${p.category}</p>
          <p class="${ {{ random_js_class('stock') | safe }} }" data-available="${p.available}">${p.available ? 'In stock' : 'Out of stock'}</p>
          <p class="${ {{ random_js_class('rating') | safe }} }">Rating: ${p.rating}</p>
        `;
        catalog.appendChild(article);
      });
      offset += data.products.length;
      if (!data.has_more) {
        btn.disabled = true;
        btn.textContent = 'No more products';
      } else {
        btn.disabled = false;
      }
    }
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    initial = PRODUCTS[:PAGE_SIZE]
    return render_template_string(
        INDEX_TEMPLATE,
        products=initial,
        has_more=len(PRODUCTS) > PAGE_SIZE,
        page_size=PAGE_SIZE,
        random_class=_random_class,
        random_js_class=_random_js_class,
    )


@app.route("/api/products")
def api_products():
    # Tiny delay to reward robust waiting strategies.
    time.sleep(0.05)
    offset = request.args.get("offset", 0, type=int)
    limit = request.args.get("limit", PAGE_SIZE, type=int)
    slice_ = PRODUCTS[offset:offset + limit]
    return jsonify({
        "products": slice_,
        "has_more": offset + limit < len(PRODUCTS),
    })


@app.route("/ground_truth")
def ground_truth():
    return jsonify(PRODUCTS)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local scraping target server")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    app.run(host=args.host, port=args.port, debug=False, use_reloader=False, threaded=True)
