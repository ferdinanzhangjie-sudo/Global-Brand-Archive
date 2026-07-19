#!/usr/bin/env python3
"""Download and track visual assets for the Global Brand Archive."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
COMPANIES_PATH = ROOT / "data" / "top100_companies" / "companies.json"
BRANDS_PATH = ROOT / "data" / "classic_brands" / "brands.json"
LOGOS_DIR = ROOT / "assets" / "logos"
PHOTOS_DIR = ROOT / "assets" / "photos"
MANIFEST_PATH = ROOT / "assets" / "asset_manifest.json"
LOGO_SOURCES_PATH = ROOT / "assets" / "logo_sources.json"
PHOTO_SOURCES_PATH = ROOT / "assets" / "photo_sources.json"
USER_AGENT = "GlobalBrandArchiveBot/0.2 (+offline research archive)"


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "asset"


def domain_from_website(website: str) -> str:
    parsed = urlparse(website)
    return parsed.netloc.removeprefix("www.")


def default_logo_url(website: str) -> str | None:
    domain = domain_from_website(website)
    return f"https://logo.clearbit.com/{domain}" if domain else None


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_records(include_brands: bool = True) -> list[dict]:
    records: list[dict] = []
    for company in load_json(COMPANIES_PATH).get("companies", []):
        records.append({"type": "company", "name": company["company_name"], "website": company["website"]})
    if include_brands:
        for brand in load_json(BRANDS_PATH).get("brands", []):
            records.append({"type": "brand", "name": brand["brand_name"], "website": brand["website"]})
    return records


def entity_dirs(record: dict) -> tuple[Path, Path]:
    slug = slugify(record["name"])
    return LOGOS_DIR / slug, PHOTOS_DIR / slug


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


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


def write_if_new(destination: Path, payload: bytes) -> tuple[bool, str]:
    digest = sha256_bytes(payload)
    if destination.exists() and sha256_bytes(destination.read_bytes()) == digest:
        return False, digest
    destination.write_bytes(payload)
    return True, digest


def prepare_assets() -> dict:
    LOGOS_DIR.mkdir(parents=True, exist_ok=True)
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "asset_directories": {"logos": str(LOGOS_DIR.relative_to(ROOT)), "photos": str(PHOTOS_DIR.relative_to(ROOT))},
        "status": "prepared",
        "source_logs": [str(LOGO_SOURCES_PATH.relative_to(ROOT)), str(PHOTO_SOURCES_PATH.relative_to(ROOT))],
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def prepare_photo_manifests(records: list[dict]) -> dict:
    results = {"generated_at": datetime.now(timezone.utc).isoformat(), "entities": []}
    for record in records:
        _, photo_dir = entity_dirs(record)
        photo_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = photo_dir / "manifest.json"
        manifest = {
            "name": record["name"],
            "type": record["type"],
            "website": record["website"],
            "asset_categories": [
                "historical_images",
                "founder_images",
                "product_images",
                "headquarters_images",
                "historical_moments",
            ],
            "items": [],
            "notes": "Add public-domain, licensed, or internally approved image source URLs before downloading photos.",
        }
        if not manifest_path.exists():
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        results["entities"].append({"name": record["name"], "manifest": str(manifest_path.relative_to(ROOT))})
    PHOTO_SOURCES_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return results


def collect_logos(limit: int | None, timeout: int, retries: int, sleep_seconds: float, dry_run: bool, include_brands: bool) -> dict:
    prepare_assets()
    records = load_records(include_brands=include_brands)
    if limit is not None:
        records = records[:limit]
    results = {"generated_at": datetime.now(timezone.utc).isoformat(), "logos": [], "failures": []}
    for record in records:
        logo_url = default_logo_url(record["website"])
        logo_dir, _ = entity_dirs(record)
        logo_dir.mkdir(parents=True, exist_ok=True)
        destination = logo_dir / "logo.png"
        entry = {
            "type": record["type"],
            "name": record["name"],
            "website": record["website"],
            "logo_source_url": logo_url,
            "local_path": str(destination.relative_to(ROOT)),
        }
        if dry_run:
            entry["status"] = "planned"
            (logo_dir / "source.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            results["logos"].append(entry)
            continue
        if not logo_url:
            entry.update({"status": "failed", "error": "missing logo source URL"})
            (logo_dir / "source.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            results["failures"].append(entry)
            continue
        payload, error = download_bytes(logo_url, timeout, retries, sleep_seconds)
        if payload is None:
            entry.update({"status": "failed", "error": error})
            (logo_dir / "source.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            results["failures"].append(entry)
            continue
        wrote, digest = write_if_new(destination, payload)
        entry.update({"status": "downloaded" if wrote else "duplicate_skipped", "sha256": digest})
        (logo_dir / "source.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        results["logos"].append(entry)
        if sleep_seconds:
            time.sleep(sleep_seconds)
    LOGO_SOURCES_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare folders and collect logo/photo source records.")
    parser.add_argument("--download-logos", action="store_true", help="Download logo candidates into assets/logos/<entity>/logo.png.")
    parser.add_argument("--companies-only", action="store_true", help="Only process company records.")
    parser.add_argument("--limit", type=int, default=None, help="Limit the number of records processed.")
    parser.add_argument("--timeout", type=int, default=15, help="HTTP timeout in seconds.")
    parser.add_argument("--retries", type=int, default=2, help="Number of retry attempts after the initial request.")
    parser.add_argument("--sleep", type=float, default=0.25, help="Delay between requests/retries.")
    parser.add_argument("--dry-run", action="store_true", help="Print planned work without downloading files.")
    args = parser.parse_args()

    include_brands = not args.companies_only
    if args.download_logos:
        result = collect_logos(args.limit, args.timeout, args.retries, args.sleep, args.dry_run, include_brands)
    else:
        prepare_assets()
        result = prepare_photo_manifests(load_records(include_brands=include_brands))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
