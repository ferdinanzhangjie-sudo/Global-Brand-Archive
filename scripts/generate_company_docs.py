#!/usr/bin/env python3
"""Generate per-company research README files."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPANIES_PATH = ROOT / "data" / "top100_companies" / "companies.json"
COMPANIES_DIR = ROOT / "data" / "top100_companies"
LOGOS_DIR = ROOT / "assets" / "logos"
PHOTOS_DIR = ROOT / "assets" / "photos"


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "company"


def render(company: dict) -> str:
    slug = slugify(company["company_name"])
    logo_path = f"../../../assets/logos/{slug}/logo.png"
    photo_manifest = f"../../../assets/photos/{slug}/manifest.json"
    return f"""# {company['company_name']} ({company['chinese_name']})

## Company Overview

- **Rank:** {company['rank']}
- **Country:** {company['country']}
- **Industry:** {company['industry']}
- **Approximate market cap:** {company['market_cap']}
- **Founded:** {company['founded_year']}
- **Website:** {company['website']}
- **Current logo:** `{logo_path}`
- **Photo manifest:** `{photo_manifest}`

## History

{company['company_name']} is included in the Global Brand Archive as a major public company in the {company['industry']} sector. This page is the company research hub for overview notes, visual references, and offline website generation.

## Timeline

- **{company['founded_year']}** — Company founded.
- **Current era** — Listed in the Global Brand Archive top public company dataset by approximate market capitalization.

## Logo Evolution Summary

The current logo is collected under `assets/logos/{slug}/`. Add verified historical logo references to `assets/photos/{slug}/manifest.json` with source URLs, licensing notes, and dates before downloading additional images.

## Major Milestones

- Established in {company['founded_year']}.
- Became a globally significant company in {company['industry']}.
- Maintains an official web presence at {company['website']}.

## Visual Research Checklist

- [ ] Current logo
- [ ] Historical logo references
- [ ] Founder images, if publicly available and properly licensed
- [ ] Important product or service images
- [ ] Headquarters or office images
- [ ] Important historical moments
"""


def main() -> int:
    companies = json.loads(COMPANIES_PATH.read_text(encoding="utf-8"))["companies"]
    for company in companies:
        slug = slugify(company["company_name"])
        (LOGOS_DIR / slug).mkdir(parents=True, exist_ok=True)
        (PHOTOS_DIR / slug).mkdir(parents=True, exist_ok=True)
        company_dir = COMPANIES_DIR / slug
        company_dir.mkdir(parents=True, exist_ok=True)
        (company_dir / "README.md").write_text(render(company), encoding="utf-8")
    print(f"Generated {len(companies)} company README files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
