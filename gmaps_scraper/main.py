"""
main.py -- CLI entry point for the Google Maps Lead Scraper.

Usage examples:
  python main.py --categories "HVAC contractor" --cities "Boston, MA" --max 50
  python main.py --scroll-depth 50 --max 120
  python main.py --resume --scroll-depth 50
  python main.py --categories "plumber" --cities "Chicago, IL" --no-headless --max 20
  python main.py --dry-run
"""

import argparse
import asyncio
import random
import re
import sys
from pathlib import Path

import config
from scraper.browser import BrowserManager
from scraper.extractor import extract_business
from scraper.filters import is_valid_lead
from scraper.maps import search_google_maps
from utils.cities import get_city_string
from utils.export import LeadExporter
from utils.logger import (
    log_error,
    log_info,
    log_job_start,
    log_success,
    log_summary_table,
    log_warning,
)


# ---------------------------------------------------------------------------
# CLI argument parsing
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Google Maps Lead Scraper -- Grady Digital",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--categories", "-c",
        type=str,
        default=None,
        help="Comma-separated categories to scrape. Default: all from config.",
    )
    parser.add_argument(
        "--cities", "-l",
        type=str,
        default=None,
        help=(
            "Pipe-separated cities in 'City, ST' format. "
            "Example: 'Boston, MA|Chicago, IL'. Default: all from config."
        ),
    )
    parser.add_argument(
        "--max", "-m",
        type=int,
        default=config.MAX_LISTINGS_PER_SEARCH,
        help=f"Max listings per search query. Default: {config.MAX_LISTINGS_PER_SEARCH}",
    )
    parser.add_argument(
        "--scroll-depth", "-s",
        type=int,
        default=config.SCROLL_ATTEMPTS,
        dest="scroll_depth",
        help=f"Override scroll attempts. Default: {config.SCROLL_ATTEMPTS}. Set 50-80 for max leads.",
    )
    parser.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Run browser headless (default: True). Use --no-headless to see browser.",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=str(config.OUTPUT_DIR),
        help=f"Output directory path. Default: {config.OUTPUT_DIR}",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        default=False,
        help="Skip city+category combos that already have an output CSV.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        dest="dry_run",
        help="Print all job combos that WOULD run, then exit.",
    )
    return parser


def _parse_categories(arg: str | None) -> list[str]:
    if arg is None:
        return list(config.TRADE_CATEGORIES)
    return [c.strip() for c in arg.split(",") if c.strip()]


def _parse_cities(arg: str | None) -> list[tuple[str, str]]:
    if arg is None:
        return list(config.US_CITIES)
    cities = []
    for part in arg.split("|"):
        part = part.strip()
        if not part:
            continue
        if "," in part:
            city, state = part.rsplit(",", 1)
            cities.append((city.strip(), state.strip()))
        else:
            log_warning(f"Could not parse city: '{part}' -- expected 'City, ST' format")
    return cities


def _combo_csv_exists(output_dir: Path, category: str, city_str: str) -> bool:
    """Check if a per-combo CSV already exists for resume mode."""
    safe_query = re.sub(r"[^\w\-]", "_", category)
    safe_location = re.sub(r"[^\w\-]", "_", city_str)
    pattern = f"leads_{safe_query}_{safe_location}_*.csv"
    return any(output_dir.glob(pattern))


# ---------------------------------------------------------------------------
# Main async orchestration
# ---------------------------------------------------------------------------

async def run(args: argparse.Namespace) -> None:
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    categories = _parse_categories(args.categories)
    cities = _parse_cities(args.cities)

    # Override config scroll/max from CLI
    config.SCROLL_ATTEMPTS = args.scroll_depth
    config.MAX_LISTINGS_PER_SEARCH = args.max

    # Build job list: all (category, city) combinations
    job_list = [
        (category, city_tuple)
        for category in categories
        for city_tuple in cities
    ]
    total_jobs = len(job_list)

    log_info(f"Total jobs: {total_jobs} ({len(categories)} categories x {len(cities)} cities)")
    log_info(f"Estimated time at ~3 min/job: {total_jobs * 3 // 60}h {total_jobs * 3 % 60}m")

    if args.dry_run:
        log_info("\n[DRY RUN] Jobs that would be executed:")
        for i, (cat, city_tuple) in enumerate(job_list, 1):
            city_str = get_city_string(city_tuple)
            log_info(f"  {i:>4}. {cat} in {city_str}")
        return

    exporter = LeadExporter(output_dir=output_dir, filename_prefix="leads")
    job_results: list[dict] = []

    for job_num, (category, city_tuple) in enumerate(job_list, 1):
        city_str = get_city_string(city_tuple)
        log_job_start(category, city_str, job_num, total_jobs)

        # Resume mode: skip if already done
        if args.resume and _combo_csv_exists(output_dir, category, city_str):
            log_info(f"Skipping (already scraped): {category} in {city_str}")
            job_results.append(
                {"category": category, "city": city_str, "leads_found": 0, "status": "skipped"}
            )
            continue

        leads_found = 0
        status = "ok"

        try:
            # Fresh browser + context per job (anti-detect requirement)
            async with BrowserManager(headless=args.headless) as bm:
                context = await bm.create_context()

                # Step 1: collect listing URLs
                search_page = await context.new_page()
                try:
                    urls = await search_google_maps(search_page, category, city_str)
                finally:
                    await search_page.close()

                log_info(f"Found {len(urls)} URLs. Extracting listings...")

                # Step 2: extract each listing
                batch_leads: list[dict] = []
                for url in urls:
                    try:
                        data = await extract_business(context, url)
                        if data and is_valid_lead(data):
                            # Tag with the search category used
                            data["category"] = data.get("category") or category
                            batch_leads.append(data)
                            log_success(f"Lead: {data['name']} | {data['phone']}")
                        await asyncio.sleep(random.uniform(config.MIN_DELAY, config.MAX_DELAY))
                    except Exception as e:
                        log_error(f"Error extracting {url}: {e}")

            # Accumulate and save per-combo CSV
            exporter.add_leads(batch_leads)
            exporter.save(category, city_str)
            leads_found = len(batch_leads)
            log_success(f"Done: {leads_found} valid leads for '{category}' in {city_str}")

        except Exception as e:
            log_error(f"Job failed ({category} / {city_str}): {e}")
            status = f"error: {e}"

        job_results.append(
            {"category": category, "city": city_str, "leads_found": leads_found, "status": status}
        )

        # Pause between jobs (anti-rate-limit)
        if job_num < total_jobs:
            pause = random.uniform(config.BATCH_PAUSE_MIN, config.BATCH_PAUSE_MAX)
            log_info(f"Pausing {pause:.1f}s before next job...")
            await asyncio.sleep(pause)

    # Save master CSV across all jobs
    master_path = exporter.save_master()

    # Print summary
    total_leads = sum(r["leads_found"] for r in job_results)
    log_info(f"\nAll jobs complete. Total leads: {total_leads}")
    log_info(f"Master CSV: {master_path}")
    log_summary_table(job_results)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
