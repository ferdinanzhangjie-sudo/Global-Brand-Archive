# Global Brand Archive User Guide

Global Brand Archive is designed to run locally after download. It does not require GitHub, a hosted server, or third-party Python packages.

## Quick Start on Windows

1. Install Python 3 if it is not already installed.
2. Double-click `START_ARCHIVE.bat` in the project folder.
3. Wait for the build messages to finish.
4. Open the generated website at:

```text
FINAL_ARCHIVE\website\index.html
```

The launcher checks for Python, runs the master archive pipeline, and reports the final website location.

## Running from a Terminal

From the project folder, run:

```bash
python scripts/build_archive.py
```

To attempt live image downloads in an environment with internet/API access, run:

```bash
python scripts/build_archive.py --download-images
```

## Opening the Archive Website

After a build completes, open this file in any browser:

```text
FINAL_ARCHIVE\website\index.html
```

The website is static and local. You can copy the entire `FINAL_ARCHIVE` folder to another computer and open it without installing a web server.

## Updating the Company Database

Edit:

```text
data\top100_companies\companies.json
```

Each company record should include:

- `rank`
- `company_name`
- `chinese_name`
- `country`
- `industry`
- `market_cap`
- `founded_year`
- `website`

After editing, rebuild the archive with `START_ARCHIVE.bat` or `python scripts/build_archive.py`.

## Adding a New Company

1. Add the company record to `data\top100_companies\companies.json`.
2. Run `python scripts/company_database.py` to validate the database.
3. Run `python scripts/build_archive.py` to regenerate company documentation, website pages, source metadata, and `FINAL_ARCHIVE`.

## Updating the Classic Brand Database

Edit:

```text
data\classic_brands\brands.json
```

Each brand record should include:

- `brand_name`
- `category`
- `country`
- `founded_year`
- `website`

## Adding a New Brand

1. Add the brand record to `data\classic_brands\brands.json`.
2. Run `python scripts/brand_database.py` to validate the database.
3. Run `python scripts/build_archive.py` to refresh source metadata and the final export.

## Image Collection Notes

`scripts/image_collector.py` uses public Wikimedia Commons and Wikipedia API endpoints. By default, the master build runs metadata collection in safe dry-run mode so the archive can build without internet access. Use `--download-images` only when your network allows outbound API access and you want to attempt actual downloads.

Every collected or prepared image source is recorded in `source.json` files under `assets\logos\<entity>\` and `assets\photos\<entity>\`.
