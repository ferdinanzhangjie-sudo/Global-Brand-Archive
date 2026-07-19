#!/usr/bin/env python3
"""Utilities for reading and validating the classic brand database."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT / "data" / "classic_brands" / "brands.json"
REQUIRED_FIELDS = ["brand_name", "category", "country", "founded_year", "website"]


def load_database(path: Path = DATABASE_PATH) -> dict:
    """Load the structured classic brand database from disk."""
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_brands(database: dict) -> list[str]:
    """Return validation errors for missing fields, blank values, and duplicates."""
    errors: list[str] = []
    brands = database.get("brands", [])

    if not isinstance(brands, list):
        return ["brands must be a list"]

    seen_names: set[str] = set()
    seen_websites: set[str] = set()

    for index, brand in enumerate(brands, start=1):
        if not isinstance(brand, dict):
            errors.append(f"brand #{index} must be an object")
            continue

        for field in REQUIRED_FIELDS:
            if field not in brand:
                errors.append(f"brand #{index} is missing required field: {field}")
            elif brand[field] in (None, "") and field != "market_cap":
                errors.append(f"brand #{index} has an empty required field: {field}")

        normalized_name = str(brand.get("brand_name", "")).strip().casefold()
        if normalized_name:
            if normalized_name in seen_names:
                errors.append(f"duplicate brand name detected: {brand.get('brand_name')}")
            seen_names.add(normalized_name)

        normalized_website = str(brand.get("website", "")).strip().rstrip("/").casefold()
        if normalized_website:
            if normalized_website in seen_websites:
                errors.append(f"duplicate website detected: {brand.get('website')}")
            seen_websites.add(normalized_website)

    return errors


def print_summary(database: dict) -> None:
    """Print a short summary for archive maintainers."""
    brands = database.get("brands", [])
    print(f"Classic brand records: {len(brands)}")
    for brand in brands:
        print(f"- {brand['brand_name']} ({brand['country']}, {brand['category']})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and summarize the classic brand database.")
    parser.add_argument("--json", action="store_true", help="Print the full database as formatted JSON.")
    args = parser.parse_args()

    database = load_database()
    errors = validate_brands(database)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    if args.json:
        print(json.dumps(database, ensure_ascii=False, indent=2))
    else:
        print_summary(database)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
