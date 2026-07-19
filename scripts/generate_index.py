#!/usr/bin/env python3
"""Generate offline HTML pages for the archive."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPANIES_PATH = ROOT / "data" / "top100_companies" / "companies.json"
BRANDS_PATH = ROOT / "data" / "classic_brands" / "brands.json"
WEBSITE_DIR = ROOT / "website"
COMPANY_PAGES_DIR = WEBSITE_DIR / "companies"
INDEX_PATH = WEBSITE_DIR / "index.html"


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "entity"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def company_item(company: dict) -> str:
    name = html.escape(company["company_name"])
    chinese_name = html.escape(company["chinese_name"])
    country = html.escape(company["country"])
    industry = html.escape(company["industry"])
    market_cap = html.escape(str(company.get("market_cap", "")))
    page = f"companies/{slugify(company['company_name'])}.html"
    search = html.escape(f"{name} {chinese_name} {country} {industry}".lower())
    return f'<article class="card company-card" data-search="{search}" data-category="{industry}"><h3><a href="{page}">{company["rank"]}. {name}</a></h3><p>{chinese_name}</p><p>{country} · {industry}</p><p>{market_cap}</p></article>'


def brand_item(brand: dict) -> str:
    name = html.escape(brand["brand_name"])
    category = html.escape(brand["category"])
    country = html.escape(brand["country"])
    website = html.escape(brand["website"])
    search = html.escape(f"{name} {country} {category}".lower())
    return f'<article class="card brand-card" data-search="{search}" data-category="{category}"><h3>{name}</h3><p>{country} · {category}</p><p><a href="{website}">{website}</a></p></article>'


def render_source_list(slug: str) -> str:
    source_files = [ROOT / "assets" / "logos" / slug / "source.json", ROOT / "assets" / "photos" / slug / "source.json"]
    items: list[str] = []
    seen_sources: set[tuple[str, str]] = set()
    for source_file in source_files:
        if not source_file.exists():
            continue
        payload = load_json(source_file)
        for asset in payload.get("assets", []):
            dedupe_key = (str(asset.get("category", "")), str(asset.get("source_url", "")))
            if dedupe_key in seen_sources:
                continue
            seen_sources.add(dedupe_key)
            image_name = html.escape(str(asset.get("image_name", "Image source")))
            category = html.escape(str(asset.get("category", "asset")))
            provider = html.escape(str(asset.get("provider", "unknown provider")))
            source_url = html.escape(str(asset.get("source_url", "")))
            license_info = html.escape(str(asset.get("license_information") or "License not recorded"))
            items.append(f'<li><strong>{category}:</strong> {image_name} — {provider}; <a href="{source_url}">source</a>; {license_info}</li>')
    if not items:
        return "<p>No collected source metadata yet.</p>"
    return "<ul>" + "\n".join(items[:24]) + "</ul>"


def render_company_page(company: dict) -> str:
    slug = slugify(company["company_name"])
    name = html.escape(company["company_name"])
    chinese_name = html.escape(company["chinese_name"])
    logo = f"../../assets/logos/{slug}/logo.png"
    photo_manifest = f"../../assets/photos/{slug}/manifest.json"
    source_list = render_source_list(slug)
    overview = f"{name} is a {html.escape(company['country'])}-based public company in {html.escape(company['industry'])}."
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{name} - Global Brand Archive</title>
</head>
<body>
  <main>
    <p><a href="../index.html">Back to index</a></p>
    <h1>{name} ({chinese_name})</h1>
    <img src="{logo}" alt="{name} logo" style="max-width: 220px; height: auto;">
    <h2>Company Overview</h2>
    <p>{overview}</p>
    <ul>
      <li><strong>Rank:</strong> {company['rank']}</li>
      <li><strong>Approximate market cap:</strong> {html.escape(str(company['market_cap']))}</li>
      <li><strong>Founded:</strong> {company['founded_year']}</li>
      <li><strong>Website:</strong> <a href="{html.escape(company['website'])}">{html.escape(company['website'])}</a></li>
    </ul>
    <h2>History</h2>
    <p>This page is generated from the company database and the company research README. Add verified historical notes and images as the archive grows.</p>
    <h2>Timeline</h2>
    <ul>
      <li><strong>{company['founded_year']}:</strong> Company founded.</li>
      <li><strong>Current era:</strong> Included in the Global Brand Archive top public company dataset.</li>
    </ul>
    <h2>Logo Evolution Summary</h2>
    <p>The current logo is stored at <code>{logo}</code>. Historical logo references should be tracked in the photo manifest.</p>
    <h2>Major Products</h2>
    <p>Major product research is tracked through the product image category and the company history notes for {name}.</p>
    <h2>Image Gallery</h2>
    <p>Photo metadata and future image sources are tracked at <code>{photo_manifest}</code>. When images are downloaded, this page can be regenerated to display local files from the asset folders.</p>
    <h2>Source Information</h2>
    {source_list}
  </main>
</body>
</html>
"""


def render_index() -> str:
    companies = load_json(COMPANIES_PATH).get("companies", [])
    brands = load_json(BRANDS_PATH).get("brands", [])
    company_items = "\n".join(company_item(company) for company in companies)
    brand_items = "\n".join(brand_item(brand) for brand in brands)
    categories = sorted({company.get("industry", "Other") for company in companies} | {brand.get("category", "Other") for brand in brands})
    category_buttons = "\n".join(f'<button type="button" onclick="filterCategory(\'{html.escape(category)}\')">{html.escape(category)}</button>' for category in categories)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Global Brand Archive</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 0; background: #f6f7f9; color: #1f2933; }}
    header {{ background: #111827; color: white; padding: 2rem; }}
    main {{ padding: 1.5rem; }}
    input {{ width: 100%; max-width: 720px; padding: .8rem; font-size: 1rem; margin: 1rem 0; }}
    nav button {{ margin: .25rem; padding: .45rem .7rem; border: 1px solid #cbd5e1; background: white; border-radius: .4rem; cursor: pointer; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 1rem; }}
    .card {{ background: white; border: 1px solid #e5e7eb; border-radius: .75rem; padding: 1rem; box-shadow: 0 1px 2px rgba(0,0,0,.04); }}
    .card h3 {{ margin-top: 0; }}
    .hidden {{ display: none; }}
  </style>
</head>
<body>
  <header>
    <h1>Global Brand Archive</h1>
    <p>Local offline research archive for global companies, classic brands, visual sources, and generated company histories.</p>
  </header>
  <main>
    <section>
      <h2>Search</h2>
      <input id="search" type="search" placeholder="Search companies, brands, countries, industries, and categories" oninput="filterCards()">
      <h2>Category Navigation</h2>
      <nav><button type="button" onclick="filterCategory('')">All</button>
{category_buttons}
      </nav>
    </section>
    <section>
      <h2>Company Cards ({len(companies)})</h2>
      <div class="grid">
{company_items}
      </div>
    </section>
    <section>
      <h2>Brand Cards ({len(brands)})</h2>
      <div class="grid">
{brand_items}
      </div>
    </section>
  </main>
  <script>
    let activeCategory = '';
    function filterCategory(category) {{ activeCategory = category.toLowerCase(); filterCards(); }}
    function filterCards() {{
      const query = document.getElementById('search').value.toLowerCase();
      document.querySelectorAll('.card').forEach(card => {{
        const matchesQuery = card.dataset.search.includes(query);
        const matchesCategory = !activeCategory || card.dataset.category.toLowerCase() === activeCategory;
        card.classList.toggle('hidden', !(matchesQuery && matchesCategory));
      }});
    }}
  </script>
</body>
</html>
"""


def main() -> int:
    WEBSITE_DIR.mkdir(parents=True, exist_ok=True)
    COMPANY_PAGES_DIR.mkdir(parents=True, exist_ok=True)
    companies = load_json(COMPANIES_PATH).get("companies", [])
    for company in companies:
        (COMPANY_PAGES_DIR / f"{slugify(company['company_name'])}.html").write_text(render_company_page(company), encoding="utf-8")
    INDEX_PATH.write_text(render_index(), encoding="utf-8")
    print(f"Generated {INDEX_PATH.relative_to(ROOT)} and {len(companies)} company pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
