#!/usr/bin/env python3
"""Master build pipeline for the Global Brand Archive.

This script is intentionally dependency-free and uses only the Python standard library so
it can run locally on Windows after the repository is downloaded.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FINAL_ARCHIVE = ROOT / "FINAL_ARCHIVE"
SUMMARY_PATH = FINAL_ARCHIVE / "archive_summary.json"


def run_step(label: str, command: list[str], required: bool = True) -> subprocess.CompletedProcess[str]:
    print(f"\n==> {label}")
    print("    " + " ".join(command))
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    if result.stdout:
        print(result.stdout.rstrip())
    if result.stderr:
        print(result.stderr.rstrip())
    if required and result.returncode != 0:
        raise SystemExit(f"Step failed: {label} (exit code {result.returncode})")
    if result.returncode == 0:
        print(f"    OK: {label}")
    else:
        print(f"    WARNING: {label} exited with {result.returncode}; continuing")
    return result


def copy_tree(source: Path, destination: Path) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination)


def count_files(path: Path) -> int:
    return sum(1 for item in path.rglob("*") if item.is_file()) if path.exists() else 0


def create_export() -> dict:
    print("\n==> Creating final export structure")
    FINAL_ARCHIVE.mkdir(exist_ok=True)
    for folder in ("website", "assets", "data"):
        copy_tree(ROOT / folder, FINAL_ARCHIVE / folder)
    readme = """# Global Brand Archive - Final Export

Open `website/index.html` in a web browser to browse the offline archive.

This export contains:

- `website/` - generated offline website pages
- `assets/` - logo/photo folders and source metadata
- `data/` - company and classic brand databases plus company research README files
- `archive_summary.json` - build summary created by `scripts/build_archive.py`
"""
    (FINAL_ARCHIVE / "README.md").write_text(readme, encoding="utf-8")
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "export_path": str(FINAL_ARCHIVE.relative_to(ROOT)),
        "website_files": count_files(FINAL_ARCHIVE / "website"),
        "asset_files": count_files(FINAL_ARCHIVE / "assets"),
        "data_files": count_files(FINAL_ARCHIVE / "data"),
        "entry_point": "FINAL_ARCHIVE/website/index.html",
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"    OK: export written to {FINAL_ARCHIVE.relative_to(ROOT)}")
    return summary


def create_archive_summary(step_results: list[dict], export_summary: dict) -> None:
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0],
        "steps": step_results,
        "export": export_summary,
    }
    (ROOT / "archive_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("\n==> Final archive summary")
    print(json.dumps(summary, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the complete local Global Brand Archive export.")
    parser.add_argument("--download-images", action="store_true", help="Attempt live API image downloads instead of metadata-only collection.")
    parser.add_argument("--image-limit", type=int, default=1, help="Image results per category for the collector.")
    parser.add_argument("--entities", nargs="*", default=["Apple", "NVIDIA", "Porsche", "Hermès"], help="Entities to refresh during the image metadata test step.")
    args = parser.parse_args()

    python = sys.executable
    step_results: list[dict] = []
    commands = [
        ("Step 1a: validate company database", [python, "scripts/company_database.py"], True),
        ("Step 1b: validate brand database", [python, "scripts/brand_database.py"], True),
    ]

    image_command = [python, "scripts/image_collector.py", "--entities", *args.entities, "--limit", str(args.image_limit)]
    if not args.download_images:
        image_command.append("--dry-run")
    commands.append(("Step 2: collect image metadata via public APIs", image_command, True))

    if args.download_images:
        commands.append(("Step 3: download available logo assets", [python, "scripts/download_assets.py", "--download-logos", "--limit", "25", "--retries", "1"], False))
    else:
        commands.append(("Step 3: prepare asset manifests for offline/local build", [python, "scripts/download_assets.py"], True))

    commands.extend([
        ("Step 4: generate company documentation", [python, "scripts/generate_company_docs.py"], True),
        ("Step 5: generate offline website pages", [python, "scripts/generate_index.py"], True),
    ])

    for label, command, required in commands:
        result = run_step(label, command, required=required)
        step_results.append({"label": label, "command": command, "exit_code": result.returncode})

    export_summary = create_export()
    create_archive_summary(step_results, export_summary)
    print("\nBuild complete.")
    print(f"Open {FINAL_ARCHIVE / 'website' / 'index.html'} in a browser.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
