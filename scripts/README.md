# Automation Scripts

This folder contains Python automation for the Global Brand Archive.

## Available Scripts

- `company_database.py` validates required fields, checks for duplicate company names/websites, and summarizes the structured company database.
- `brand_database.py` validates required fields, checks for duplicate brand names/websites, and summarizes the structured classic brand database.
- `download_assets.py` prepares per-entity logo/photo asset folders, can download logo files with retries, records logo source URLs, prevents duplicate rewrites, and captures failed download attempts.
- `generate_company_docs.py` generates per-company research README files for overview, history, timeline, logo evolution, and milestones.
- `image_collector.py` searches Wikimedia Commons/Wikipedia API sources, stores visual asset metadata, records licenses/source URLs, downloads images when possible, and captures failures.
- `generate_index.py` generates an offline HTML index and individual company pages in `website/`.

## Common Commands

```bash
python3 scripts/company_database.py
python3 scripts/brand_database.py
python3 scripts/download_assets.py
python3 scripts/download_assets.py --download-logos --dry-run --limit 10
python3 scripts/generate_company_docs.py
python3 scripts/image_collector.py --entities Apple NVIDIA Porsche Hermès --dry-run --limit 2
python3 scripts/generate_index.py
```

Run logo downloads without `--dry-run` only after reviewing planned source URLs and confirming the collection policy for the target assets.

## Planned Extensions

Future scripts can build on this foundation to:

- Automatically collect structured company and brand information from approved sources.
- Download and normalize logo assets.
- Organize photos and other media files.
- Track source references for offline research.
- Generate detailed static website pages from archived data.
