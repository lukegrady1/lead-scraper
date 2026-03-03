"""
utils/export.py -- CSV export and deduplication logic.
"""

import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from utils.logger import log_info, log_warning, log_success

# Column order per spec (Section 12)
CSV_COLUMNS = [
    "name",
    "phone",
    "address",
    "category",
    "rating",
    "review_count",
    "maps_url",
    "scraped_at",
]


def _safe_filename(text: str) -> str:
    """Convert arbitrary text to a filesystem-safe string."""
    return re.sub(r"[^\w\-]", "_", text)


class LeadExporter:
    """
    Accumulates leads from multiple city/category scrapes and writes CSVs.

    Usage:
        exporter = LeadExporter(output_dir=Path('./output'), filename_prefix='leads')
        exporter.add_leads(leads_list)
        path = exporter.save(query='plumber', location='Boston MA')
        exporter.save_master()
    """

    def __init__(self, output_dir: Path, filename_prefix: str = "leads"):
        self.output_dir = output_dir
        self.filename_prefix = filename_prefix
        self.all_leads: list[dict] = []
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def add_leads(self, leads: list[dict]) -> None:
        """Append a batch of leads to the internal accumulator."""
        self.all_leads.extend(leads)

    def _dedup_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Deduplicate by phone (primary) then by name+address combo (secondary).
        Keeps first occurrence.
        """
        if df.empty:
            return df

        # Primary dedup: phone (non-empty)
        has_phone = df["phone"].str.strip().astype(bool)
        with_phone = df[has_phone].drop_duplicates(subset=["phone"], keep="first")
        without_phone = df[~has_phone]

        # Secondary dedup on no-phone rows: name + address
        without_phone = without_phone.drop_duplicates(
            subset=["name", "address"], keep="first"
        )

        result = pd.concat([with_phone, without_phone], ignore_index=True)
        return result

    def _write_csv(self, df: pd.DataFrame, filepath: Path) -> Path:
        """Write DataFrame to CSV with UTF-8-sig encoding (Excel compatible)."""
        # Ensure all required columns exist
        for col in CSV_COLUMNS:
            if col not in df.columns:
                df[col] = ""

        df = df[CSV_COLUMNS]

        try:
            df.to_csv(filepath, index=False, encoding="utf-8-sig")
            return filepath
        except PermissionError:
            # Fall back to alternate filename
            retry_path = filepath.with_stem(filepath.stem + "_retry")
            log_warning(f"Permission error writing {filepath}. Trying {retry_path}")
            df.to_csv(retry_path, index=False, encoding="utf-8-sig")
            return retry_path

    def save(self, query: str, location: str) -> Path:
        """
        Write current batch (since last save) to a per-combo CSV.
        Applies deduplication within the batch.
        Returns the Path of the saved file.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_query = _safe_filename(query)
        safe_location = _safe_filename(location)
        filename = f"{self.filename_prefix}_{safe_query}_{safe_location}_{timestamp}.csv"
        filepath = self.output_dir / filename

        if not self.all_leads:
            log_warning(f"No leads to save for {query} / {location}")
            df = pd.DataFrame(columns=CSV_COLUMNS)
        else:
            df = pd.DataFrame(self.all_leads)
            df = self._dedup_df(df)

        saved_path = self._write_csv(df, filepath)
        log_success(f"Saved {len(df)} leads -> {saved_path}")
        return saved_path

    def save_master(self) -> Path:
        """
        Save ALL accumulated leads into a single master CSV with global dedup.
        This is the primary output for Grady Digital outreach.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"master_{timestamp}.csv"
        filepath = self.output_dir / filename

        if not self.all_leads:
            log_warning("No leads accumulated for master CSV.")
            df = pd.DataFrame(columns=CSV_COLUMNS)
        else:
            df = pd.DataFrame(self.all_leads)
            before = len(df)
            df = self._dedup_df(df)
            after = len(df)
            log_info(f"Master dedup: {before} -> {after} leads ({before - after} duplicates removed)")

        saved_path = self._write_csv(df, filepath)
        log_success(f"Master CSV saved: {saved_path} ({len(df)} leads)")
        return saved_path
