"""Phase 2: Download macroeconomic and bond yield series directly from FRED CSV endpoints.

Usage:
    uv run python src/fetch_fred.py           # Download missing series (or all on first run)
    uv run python src/fetch_fred.py --force   # Re-download all series fresh from FRED
"""

from __future__ import annotations

import argparse
import io
import sys
import time
from pathlib import Path

import pandas as pd
import requests

# Allow running directly as `python src/fetch_fred.py`
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import FRED_SERIES, RAW_FETCH_START, RAW_FRED_DIR

FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
HEADERS = {"User-Agent": "US-Corporate-Bond-YTM-Research/1.0 (Python requests)"}


def fetch_series(series_id: str, session: requests.Session, retries: int = 3) -> pd.DataFrame:
    """Fetch a single FRED series via its public fredgraph.csv endpoint."""
    params = {"id": series_id, "cosd": RAW_FETCH_START}
    last_err: Exception | None = None

    for attempt in range(1, retries + 1):
        try:
            resp = session.get(FRED_CSV_URL, params=params, headers=HEADERS, timeout=(8, 30))
            resp.raise_for_status()
            text = resp.text.strip()
            if not text or text.lower().startswith("<!doctype") or text.lower().startswith("<html"):
                raise ValueError(f"Unexpected HTML response for FRED series {series_id}")
            df = pd.read_csv(io.StringIO(text))
            if df.shape[1] != 2:
                raise ValueError(f"Expected 2 columns for {series_id}, got {df.columns.tolist()}")
            df.columns = ["date", series_id]
            return df
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < retries:
                time.sleep(1.5 * attempt)

    raise RuntimeError(f"Failed to download {series_id} after {retries} attempts: {last_err}")


def summarize_series(series_id: str, df: pd.DataFrame) -> dict[str, object]:
    """Return coverage stats for a downloaded FRED DataFrame."""
    dates = pd.to_datetime(df["date"], errors="coerce")
    vals = pd.to_numeric(df[series_id], errors="coerce")
    valid = df.loc[dates.notna() & vals.notna()].copy()
    valid_dates = dates[dates.notna() & vals.notna()]
    return {
        "series_id": series_id,
        "col": FRED_SERIES[series_id]["col"],
        "freq": FRED_SERIES[series_id]["freq"],
        "rows_total": len(df),
        "rows_valid": len(valid),
        "missing_raw": int((vals.isna()).sum()),
        "start_date": valid_dates.min().strftime("%Y-%m-%d") if len(valid_dates) else "N/A",
        "end_date": valid_dates.max().strftime("%Y-%m-%d") if len(valid_dates) else "N/A",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Download FRED CSV series for Phase 2.")
    parser.add_argument("--force", action="store_true", help="Re-download even if CSV already exists.")
    args = parser.parse_args()

    RAW_FRED_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()

    summaries: list[dict[str, object]] = []
    failures: list[tuple[str, str]] = []

    print(f"Downloading {len(FRED_SERIES)} FRED series into {RAW_FRED_DIR} (from {RAW_FETCH_START})...\n")

    for series_id, meta in FRED_SERIES.items():
        out_path = RAW_FRED_DIR / f"{series_id}.csv"
        try:
            if out_path.exists() and not args.force:
                df = pd.read_csv(out_path)
                status = "CACHED"
            else:
                df = fetch_series(series_id, session)
                df.to_csv(out_path, index=False)
                status = "FETCHED"
                time.sleep(0.2)  # Polite pacing against FRED public endpoint

            info = summarize_series(series_id, df)
            summaries.append(info)
            print(
                f"  [{status:7s}] {series_id:10s} -> {meta['col']:12s} | "
                f"{info['start_date']} to {info['end_date']} | "
                f"{info['rows_valid']:6d} valid ({info['missing_raw']:4d} missing)",
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001
            failures.append((series_id, str(exc)))
            print(f"  [FAILED ] {series_id:10s}: {exc}")

    summary_df = pd.DataFrame(summaries)
    summary_path = RAW_FRED_DIR / "_download_summary.csv"
    summary_df.to_csv(summary_path, index=False)

    print(f"\nSaved coverage manifest to {summary_path}")
    if failures:
        print("\nFailed series:")
        for sid, msg in failures:
            print(f"  - {sid}: {msg}")
        sys.exit(1)

    print(f"All {len(summaries)} FRED series verified successfully.")


if __name__ == "__main__":
    main()
