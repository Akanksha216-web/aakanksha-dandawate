
import argparse
from pathlib import Path

import pandas as pd


FLAG_COLUMNS = [
    "station_id",
    "channel",
    "start_utc",
    "end_utc",
    "issue",
    "action",
    "note",
]

WEATHER_COLUMNS = [
    "timestamp_utc",
    "temp_c",
    "rh_pct",
    "pressure_hpa",
    "wind_kmh",
    "wind_dir_deg",
    "rain_mm",
    "ghi_wm2",
]


def format_timestamp(timestamp):
    """Format a timestamp for the flags CSV."""

    if pd.isna(timestamp):
        return ""

    return timestamp.strftime("%Y-%m-%d %H:%M")


def load_station_files(data_pack):
    """Load and validate all station CSV files in the data pack."""

    data_dir = data_pack / "data"

    if not data_dir.is_dir():
        raise FileNotFoundError(
            f"Expected data directory not found: {data_dir}"
        )

    station_files = sorted(data_dir.glob("S*.csv"))

    if not station_files:
        raise FileNotFoundError(
            f"No station CSV files found in: {data_dir}"
        )

    stations = {}

    for csv_path in station_files:
        station_id = csv_path.stem

        df = pd.read_csv(csv_path)

        missing_columns = [
            column
            for column in WEATHER_COLUMNS
            if column not in df.columns
        ]

        if missing_columns:
            print(
                f"WARNING: {station_id} skipped. "
                f"Missing columns: {missing_columns}"
            )
            continue

        df["timestamp_utc"] = pd.to_datetime(
            df["timestamp_utc"],
            utc=True,
            errors="coerce"
        )

        invalid_timestamps = df["timestamp_utc"].isna().sum()

        if invalid_timestamps:
            print(
                f"WARNING: {station_id} has "
                f"{invalid_timestamps} invalid timestamps"
            )

        stations[station_id] = df

        print(
            f"Loaded {station_id}: "
            f"{len(df)} rows"
        )

    return stations


def detect_timestamp_issues(station_id, df):
    """Detect timestamp and record-integrity issues for one station."""

    flags = []

    # Check 1: Invalid timestamps
    invalid_count = df["timestamp_utc"].isna().sum()

    if invalid_count:
        flags.append({
            "station_id": station_id,
            "channel": "all",
            "start_utc": "",
            "end_utc": "",
            "issue": "invalid timestamps",
            "action": "exclude",
            "note": (
                f"{invalid_count} records have unparseable timestamps "
                "and cannot be placed reliably in chronological order."
            )
        })

    valid_df = df.dropna(subset=["timestamp_utc"]).copy()

    # Check 2: Duplicate timestamps
    duplicate_rows = valid_df[
        valid_df["timestamp_utc"].duplicated(keep=False)
    ]

    if not duplicate_rows.empty:

        # Identify timestamps with identical complete records
        exact_duplicate_mask = valid_df.duplicated(
            subset=WEATHER_COLUMNS,
            keep=False
        )

        exact_duplicate_indices = set(
            valid_df.index[exact_duplicate_mask]
        )

        duplicate_indices = set(duplicate_rows.index)

        all_duplicate_rows_exact = (
            duplicate_indices.issubset(exact_duplicate_indices)
        )

        duplicate_times = (
            duplicate_rows["timestamp_utc"]
            .drop_duplicates()
            .sort_values()
        )

        start = duplicate_times.min()
        end = duplicate_times.max()

        if all_duplicate_rows_exact:
            issue = "exact duplicate records"
            action = "correct"
            note = (
                "Repeated records have identical timestamps and "
                "measurements; retain one copy of each exact record."
            )
        else:
            issue = "duplicate timestamps with conflicting measurements"
            action = "keep"
            note = (
                "Different measurements share timestamps; preserve "
                "the records pending clock-alignment investigation."
            )

        flags.append({
            "station_id": station_id,
            "channel": "all",
            "start_utc": format_timestamp(start),
            "end_utc": format_timestamp(end),
            "issue": issue,
            "action": action,
            "note": note
        })

    # Check 3: Missing ten-minute intervals
    unique_times = (
        valid_df["timestamp_utc"]
        .drop_duplicates()
        .sort_values()
        .reset_index(drop=True)
    )

    intervals = unique_times.diff()

    gap_mask = intervals > pd.Timedelta(minutes=10)

    if gap_mask.any():

        gap_positions = intervals[gap_mask]

        for position, interval in gap_positions.items():

            current_time = unique_times.iloc[position]
            previous_time = unique_times.iloc[position - 1]

            missing_count = (
                interval / pd.Timedelta(minutes=10)
            ) - 1

            flags.append({
                "station_id": station_id,
                "channel": "all",
                "start_utc": format_timestamp(previous_time),
                "end_utc": format_timestamp(current_time),
                "issue": "missing timestamp interval",
                "action": "keep",
                "note": (
                    f"A gap of {interval} occurs between records, "
                    f"equivalent to approximately {missing_count:g} "
                    "missing ten-minute intervals. Do not interpolate."
                )
            })

    return flags




def detect_physical_range_issues(station_id, df):
    """Detect measurements outside basic physical ranges."""

    flags = []

    # Values at or above 100% help identify saturation episodes.
    saturation_mask = df["rh_pct"] >= 100

    saturation_rows = (
        df[saturation_mask]
        .dropna(subset=["timestamp_utc"])
        .sort_values("timestamp_utc")
    )

    if saturation_rows.empty:
        return flags

    # Split episodes when consecutive saturation readings
    # are separated by more than ten minutes.
    time_gaps = (
        saturation_rows["timestamp_utc"].diff()
        > pd.Timedelta(minutes=10)
    )

    episode_ids = time_gaps.cumsum()

    for _, episode in saturation_rows.groupby(episode_ids):

        invalid_count = (episode["rh_pct"] > 100).sum()

        if invalid_count == 0:
            continue

        start = episode["timestamp_utc"].min()
        end = episode["timestamp_utc"].max()

        flags.append({
            "station_id": station_id,
            "channel": "rh_pct",
            "start_utc": format_timestamp(start),
            "end_utc": format_timestamp(end),
            "issue": "relative humidity saturation and out-of-range readings",
            "action": "exclude",
            "note": (
                f"{invalid_count} of {len(episode)} readings "
                "are above 100% relative humidity. "
                "Preserve original values and exclude affected "
                "readings from humidity analysis."
            )
        })

    return flags




def main():
    parser = argparse.ArgumentParser(
        description="Weather station data-quality checker"
    )

    parser.add_argument(
        "data_pack",
        type=Path,
        help="Path to the weather station data pack"
    )

    args = parser.parse_args()

    data_pack = args.data_pack.resolve()

    stations = load_station_files(data_pack)

    # Run timestamp integrity checks
    flags = []

    for station_id, df in stations.items():

        timestamp_flags = detect_timestamp_issues(
        station_id,
        df
    )

        range_flags = detect_physical_range_issues(
        station_id,
        df
    )

        flags.extend(timestamp_flags)
        flags.extend(range_flags)

    # Create and save the flags CSV
    flags_df = pd.DataFrame(
        flags,
        columns=FLAG_COLUMNS
    )

    flags_df.to_csv("flags.csv", index=False)

    print("\n========== CHECKER SUMMARY ==========")
    print(f"Stations loaded: {len(stations)}")
    print(f"Flags generated: {len(flags_df)}")
    print(f"Output file: {Path('flags.csv').resolve()}")


if __name__ == "__main__":
    main()
