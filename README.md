# Global Brand Archive

Global Brand Archive is an offline research archive for global companies and iconic brands. The project is designed to collect structured company information, preserve brand assets, track research sources, and generate a browsable offline website for long-term reference.

## Project Purpose

The goal of this repository is to provide a durable foundation for researching, organizing, and preserving information about major companies and classic brands around the world. Future phases will add automated Python workflows for collecting company profiles, downloading logos and photos, validating sources, and publishing the archive as a local static website.

## Folder Structure

```text
/
├── data/
│   ├── top100_companies/
│   └── classic_brands/
├── assets/
│   ├── logos/
│   └── photos/
├── sources/
├── scripts/
├── website/
└── README.md
```

### `data/`

Stores structured archive records.

- `data/top100_companies/` will contain company records for leading global companies.
- `data/classic_brands/` will contain records for historically important and iconic brands.

### `assets/`

Stores downloaded and curated media assets.

- `assets/logos/` is reserved for company and brand logo files.
- `assets/photos/` is reserved for related photos, product images, headquarters images, and other visual research material.

### `sources/`

Stores source notes, citations, source manifests, and reference material used to verify archived information.

### `scripts/`

Stores Python automation scripts. Future scripts will collect company information, download logos, organize image assets, validate metadata, and generate the offline website.

### `website/`

Stores generated or hand-authored static website files for offline browsing of the archive.

## Future Data Collection Workflow

1. **Collect company and brand metadata**
   - Gather names, founding dates, founders, headquarters, industries, official websites, and summary descriptions.
   - Store records in structured files under `data/top100_companies/` and `data/classic_brands/`.

2. **Track sources**
   - Record official company pages, annual reports, reputable encyclopedic references, and other research sources under `sources/`.
   - Link each data record back to its supporting source notes or manifests.

3. **Download and organize assets**
   - Save logo files in `assets/logos/`.
   - Save photos and supporting images in `assets/photos/`.
   - Use consistent names so data records can reference assets reliably.

4. **Validate the archive**
   - Run Python scripts from `scripts/` to check for missing metadata, broken asset references, duplicate records, and incomplete citations.

5. **Generate the offline website**
   - Use future automation to transform archived data and assets into static pages under `website/`.
   - Keep the website usable without an internet connection.

## Automation Roadmap

Future Python scripts should be able to:

- Collect company information from approved source lists.
- Download and store logos in a predictable directory structure.
- Organize images by company, brand, category, and source.
- Produce indexes and static pages for an offline research website.
- Report missing data, missing sources, and missing media assets.

## Running the Scripts

Use Python 3 from the repository root to validate databases, prepare asset folders, and generate the offline website index.

```bash
python3 scripts/company_database.py
python3 scripts/brand_database.py
python3 scripts/download_assets.py
python3 scripts/download_assets.py --download-logos --dry-run --limit 10
python3 scripts/generate_company_docs.py
python3 scripts/image_collector.py --entities Apple NVIDIA Porsche Hermès --dry-run --limit 2
python3 scripts/generate_index.py
```

### Script Responsibilities

- `scripts/company_database.py` validates required fields, detects duplicate company names/websites, and summarizes `data/top100_companies/companies.json`.
- `scripts/brand_database.py` validates required fields, detects duplicate brand names/websites, and summarizes `data/classic_brands/brands.json`.
- `scripts/download_assets.py` prepares per-entity logo/photo folders, can download logos with `--download-logos`, records logo source URLs in `assets/logo_sources.json`, writes per-logo `source.json` files, and captures failed download attempts.
- `scripts/generate_company_docs.py` creates per-company research README files with overview, history, timeline, logo evolution, milestones, and visual research checklists.
- `scripts/image_collector.py` uses Wikimedia Commons and Wikipedia API endpoints to search visual assets, collect metadata, download available images when network access allows, record source/license information, and capture failures.
- `scripts/generate_index.py` creates `website/index.html` and per-company offline pages from the company, brand, and image source metadata.

Use `--dry-run` before real logo downloads to inspect planned source URLs and local filenames. Future phases can extend the downloader with curated source manifests and stricter attribution rules.
