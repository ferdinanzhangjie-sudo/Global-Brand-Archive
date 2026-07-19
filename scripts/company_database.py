#!/usr/bin/env python3
"""Utilities for reading and validating the company database."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT / "data" / "top100_companies" / "companies.json"
REQUIRED_FIELDS = [
    "rank",
    "company_name",
    "chinese_name",
    "country",
    "industry",
    "market_cap",
    "founded_year",
    "website",
]


def load_database(path: Path = DATABASE_PATH) -> dict:
    """Load the structured company database from disk."""
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_companies(database: dict) -> list[str]:
    """Return validation errors for missing fields, blank values, and duplicates."""
    errors: list[str] = []
    companies = database.get("companies", [])

    if not isinstance(companies, list):
        return ["companies must be a list"]

    seen_names: set[str] = set()
    seen_websites: set[str] = set()

    for index, company in enumerate(companies, start=1):
        if not isinstance(company, dict):
            errors.append(f"company #{index} must be an object")
            continue

        for field in REQUIRED_FIELDS:
            if field not in company:
                errors.append(f"company #{index} is missing required field: {field}")
            elif company[field] in (None, "") and field != "market_cap":
                errors.append(f"company #{index} has an empty required field: {field}")

        normalized_name = str(company.get("company_name", "")).strip().casefold()
        if normalized_name:
            if normalized_name in seen_names:
                errors.append(f"duplicate company name detected: {company.get('company_name')}")
            seen_names.add(normalized_name)

        normalized_website = str(company.get("website", "")).strip().rstrip("/").casefold()
        if normalized_website:
            if normalized_website in seen_websites:
                errors.append(f"duplicate website detected: {company.get('website')}")
            seen_websites.add(normalized_website)

    return errors


def print_summary(database: dict) -> None:
    """Print a short summary for archive maintainers."""
    companies = database.get("companies", [])
    print(f"Company records: {len(companies)}")
    for company in companies:
        print(f"{company['rank']}. {company['company_name']} ({company['country']})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and summarize the company database.")
    parser.add_argument("--json", action="store_true", help="Print the full database as formatted JSON.")
    args = parser.parse_args()

    database = load_database()
    errors = validate_companies(database)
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
