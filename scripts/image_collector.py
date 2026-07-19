#!/usr/bin/env python3
"""API-based visual asset collector for Global Brand Archive.

The collector prioritizes Wikimedia Commons and Wikipedia public image APIs instead of
scraping company websites. It can run in dry-run mode to prepare source metadata without
writing image binaries, or in download mode when the environment permits outbound HTTP.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
COMPANIES_PATH = ROOT / "data" / "top100_companies" / "companies.json"
BRANDS_PATH = ROOT / "data" / "classic_brands" / "brands.json"
LOGOS_DIR = ROOT / "assets" / "logos"
PHOTOS_DIR = ROOT / "assets" / "photos"
IMAGE_SOURCES_PATH = ROOT / "assets" / "image_sources.json"
USER_AGENT = "GlobalBrandArchive/0.3 (offline visual research; contact: local archive)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"

COMPANY_CATEGORIES = {
    "current_logo": "{name} logo",
    "historical_logo": "{name} historical logo",
    "founder": "{name} founder",
    "product": "{name} product",
    "headquarters": "{name} headquarters",
    "milestone": "{name} history",
}
BRAND_CATEGORIES = {
    "current_logo": "{name} logo",
    "historical_logo": "{name} historical logo",
    "iconic_product": "{name} iconic product",
    "brand_history": "{name} history",
    "cultural_moment": "{name} cultural moment",
}


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "entity"


def request_json(url: str, timeout: int, retries: int, sleep_seconds: float) -> tuple[dict[str, Any] | None, str | None]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_error: str | None = None
    for attempt in range(1, retries + 2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8")), None
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
            last_error = f"attempt {attempt}: {error}"
            if attempt <= retries:
                time.sleep(sleep_seconds)
    return None, last_error


def download_bytes(url: str, timeout: int, retries: int, sleep_seconds: float) -> tuple[bytes | None, str | None]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_error: str | None = None
    for attempt in range(1, retries + 2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read(), None
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = f"attempt {attempt}: {error}"
            if attempt <= retries:
                time.sleep(sleep_seconds)
    return None, last_error


def commons_search_url(query: str, limit: int) -> str:
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|mime|size|extmetadata",
        "format": "json",
    }
    return f"{COMMONS_API}?{urllib.parse.urlencode(params)}"


def wikipedia_pageimage_url(title: str) -> str:
    params = {
        "action": "query",
        "titles": title,
        "prop": "pageimages|pageterms",
        "piprop": "original|name",
        "format": "json",
    }
    return f"{WIKIPEDIA_API}?{urllib.parse.urlencode(params)}"


def clean_html(value: str | None) -> str | None:
    if not value:
        return None
    return re.sub(r"<[^>]+>", "", value).strip() or None


def normalize_commons_pages(payload: dict[str, Any], category: str, query: str) -> list[dict[str, Any]]:
    pages = payload.get("query", {}).get("pages", {})
    assets: list[dict[str, Any]] = []
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        metadata = info.get("extmetadata", {})
        image_url = info.get("url")
        if not image_url:
            continue
        title = page.get("title", "Wikimedia Commons image")
        license_short = clean_html((metadata.get("LicenseShortName") or {}).get("value"))
        license_url = clean_html((metadata.get("LicenseUrl") or {}).get("value"))
        attribution = clean_html((metadata.get("Attribution") or metadata.get("Artist") or {}).get("value"))
        assets.append({
            "image_name": title.replace("File:", ""),
            "category": category,
            "query": query,
            "source_url": image_url,
            "description_url": info.get("descriptionurl"),
            "provider": "Wikimedia Commons API",
            "license_information": license_short,
            "license_url": license_url,
            "attribution": attribution,
            "collection_date": datetime.now(timezone.utc).isoformat(),
            "status": "metadata_collected",
        })
    return assets


def fallback_metadata(name: str, entity_type: str, category: str, query: str) -> dict[str, Any]:
    """Create deterministic source metadata when API access is blocked."""
    source_url = commons_search_url(query, 5)
    return {
        "image_name": f"{name} - {category} search",
        "category": category,
        "query": query,
        "source_url": source_url,
        "provider": "Wikimedia Commons API",
        "license_information": "See individual Wikimedia Commons search results",
        "license_url": None,
        "attribution": None,
        "collection_date": datetime.now(timezone.utc).isoformat(),
        "status": "api_search_prepared",
        "notes": f"Prepared API source metadata for {entity_type}; download when API access is available.",
    }


def load_entities(selected_names: set[str] | None) -> list[dict[str, Any]]:
    entities: list[dict[str, Any]] = []
    companies = json.loads(COMPANIES_PATH.read_text(encoding="utf-8")).get("companies", [])
    brands = json.loads(BRANDS_PATH.read_text(encoding="utf-8")).get("brands", [])
    for company in companies:
        name = company["company_name"]
        if selected_names is None or name.casefold() in selected_names or name.split()[0].casefold() in selected_names:
            entities.append({"type": "company", "name": name, "website": company["website"], "categories": COMPANY_CATEGORIES})
    for brand in brands:
        name = brand["brand_name"]
        if selected_names is None or name.casefold() in selected_names:
            entities.append({"type": "brand", "name": name, "website": brand["website"], "categories": BRAND_CATEGORIES})
    return entities


def target_path(entity: dict[str, Any], asset: dict[str, Any]) -> Path:
    base = LOGOS_DIR if "logo" in asset["category"] else PHOTOS_DIR
    extension = Path(urllib.parse.urlparse(asset["source_url"]).path).suffix or ".jpg"
    filename = f"{slugify(asset['category'])}-{slugify(asset['image_name'])}{extension[:10]}"
    return base / slugify(entity["name"]) / filename


def write_source_file(entity: dict[str, Any], assets: list[dict[str, Any]], failures: list[dict[str, Any]]) -> None:
    payload = {
        "entity_name": entity["name"],
        "entity_type": entity["type"],
        "website": entity["website"],
        "collection_date": datetime.now(timezone.utc).isoformat(),
        "assets": assets,
        "failures": failures,
    }
    for directory in (LOGOS_DIR / slugify(entity["name"]), PHOTOS_DIR / slugify(entity["name"])):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "source.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def collect_entity(entity: dict[str, Any], limit: int, timeout: int, retries: int, sleep_seconds: float, dry_run: bool) -> dict[str, Any]:
    assets: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for category, template in entity["categories"].items():
        query = template.format(name=entity["name"])
        url = commons_search_url(query, limit)
        if dry_run:
            assets.append(fallback_metadata(entity["name"], entity["type"], category, query))
            continue
        payload, error = request_json(url, timeout, retries, sleep_seconds)
        if payload is None:
            fallback = fallback_metadata(entity["name"], entity["type"], category, query)
            fallback["status"] = "api_failed_metadata_prepared"
            fallback["error"] = error
            assets.append(fallback)
            failures.append({"category": category, "query": query, "provider": "Wikimedia Commons API", "error": error})
            continue
        found = normalize_commons_pages(payload, category, query)
        if not found:
            failures.append({"category": category, "query": query, "provider": "Wikimedia Commons API", "error": "no image results"})
        for asset in found:
            image_bytes, download_error = download_bytes(asset["source_url"], timeout, retries, sleep_seconds)
            path = target_path(entity, asset)
            path.parent.mkdir(parents=True, exist_ok=True)
            asset["local_path"] = str(path.relative_to(ROOT))
            if image_bytes is None:
                asset["status"] = "metadata_collected_download_failed"
                asset["error"] = download_error
                failures.append({"category": category, "source_url": asset["source_url"], "error": download_error})
            else:
                digest = hashlib.sha256(image_bytes).hexdigest()
                if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
                    asset["status"] = "duplicate_skipped"
                else:
                    path.write_bytes(image_bytes)
                    asset["status"] = "downloaded"
                asset["sha256"] = digest
            assets.append(asset)
    write_source_file(entity, assets, failures)
    return {"entity_name": entity["name"], "entity_type": entity["type"], "assets": len(assets), "failures": failures}


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect public visual assets via Wikimedia/Wikipedia APIs.")
    parser.add_argument("--entities", nargs="*", help="Entity names to collect. Omit to process all companies and brands.")
    parser.add_argument("--limit", type=int, default=3, help="Image results per category.")
    parser.add_argument("--timeout", type=int, default=20, help="HTTP timeout in seconds.")
    parser.add_argument("--retries", type=int, default=2, help="Retry attempts after the first request.")
    parser.add_argument("--sleep", type=float, default=0.5, help="Delay between retries.")
    parser.add_argument("--dry-run", action="store_true", help="Prepare source metadata without API calls or downloads.")
    args = parser.parse_args()

    selected = {name.casefold() for name in args.entities} if args.entities else None
    entities = load_entities(selected)
    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "dry_run" if args.dry_run else "download",
        "providers": ["Wikimedia Commons API", "Wikipedia API"],
        "entities": [],
    }
    for entity in entities:
        results["entities"].append(collect_entity(entity, args.limit, args.timeout, args.retries, args.sleep, args.dry_run))
    IMAGE_SOURCES_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
