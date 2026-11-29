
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


def format_duration(interval):
    """Format a pandas time interval as readable days, hours and minutes."""

    total_minutes = int(interval.total_seconds() // 60)

    days, remaining_minutes = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(remaining_minutes, 60)

    parts = []

    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")

    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")

    if minutes:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")

    return " ".join(parts) if parts else "0 minutes"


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
                "Repeated records have identical timestamps and measurements, "
                "so retain one copy of each exact record."
            )
        else:
            issue = "duplicate timestamps with conflicting measurements"
            action = "keep"
            note = (
                "Different measurements share duplicate timestamps, so preserve both "
                "records pending GPS-based clock-alignment review."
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
                    f"A gap of {format_duration(interval)} represents approximately "
                    f"{missing_count:g} missing ten-minute intervals, which must remain "
                    "missing rather than be interpolated."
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
                f"{invalid_count} of {len(episode)} readings exceed 100% relative humidity; "
                "exclude only those out-of-range readings and preserve the original values."
            )
        })

    return flags


def detect_network_pressure_steps(stations):
    """Detect abrupt station-specific pressure changes."""

    flags = []

    pressure_series = {}

    # Prepare one pressure series per station.
    for station_id, df in stations.items():

        valid = df.dropna(
            subset=["timestamp_utc", "pressure_hpa"]
        ).copy()

        # Exclude stations with conflicting duplicate timestamps.
        duplicate_rows = valid[
            valid["timestamp_utc"].duplicated(keep=False)
        ]

        if not duplicate_rows.empty:

            conflicting = (
                duplicate_rows.groupby("timestamp_utc")["pressure_hpa"]
                .nunique()
                .gt(1)
                .any()
            )

            if conflicting:
                continue

        valid = valid.drop_duplicates(
            subset=["timestamp_utc"],
            keep="first"
        )

        series = valid.set_index(
            "timestamp_utc"
        )["pressure_hpa"].sort_index()

        pressure_series[station_id] = series

    if len(pressure_series) < 4:
        return flags

    # Align all station measurements by timestamp.
    pressure = pd.concat(
        pressure_series,
        axis=1
    ).sort_index()

    # Calculate ten-minute pressure changes.
    changes = pressure.diff()

    # Only retain changes across consecutive ten-minute intervals.
    consecutive = (
        pressure.index.to_series().diff()
        == pd.Timedelta(minutes=10)
    )

    changes = changes.where(consecutive, axis=0)

    # Compare each station against the median change
    # observed at the other available stations.
    for station_id in pressure.columns:

        station_change = changes[station_id]

        peer_changes = changes.drop(
            columns=station_id
        )

        peer_median = peer_changes.median(axis=1)
        peer_count = peer_changes.count(axis=1)

        adjusted_change = station_change - peer_median

        suspicious = (
            (adjusted_change.abs() >= 3.0)
            & (peer_count >= 3)
        )

        event_times = pressure.index[suspicious.fillna(False)]

        for event_time in event_times:

            position = pressure.index.get_loc(event_time)

            previous_time = pressure.index[position - 1]

            flags.append({
                "station_id": station_id,
                "channel": "pressure_hpa",
                "start_utc": format_timestamp(previous_time),
                "end_utc": format_timestamp(event_time),
                "issue": "station-specific pressure discontinuity",
                "action": "keep",
                "note": (
                    f"Pressure changed by {station_change.loc[event_time]:+.2f} hPa "
                    f"while the median change at other stations was "
                    f"{peer_median.loc[event_time]:+.2f} hPa, so preserve original "
                    "values pending calibration review."
                )
            })

    return flags


def detect_network_wind_changes(stations):
    """Detect sustained station-specific changes in daily wind speed."""

    flags = []
    daily_wind = {}

    # Prepare daily wind-speed summaries for each station.
    for station_id, df in stations.items():

        valid = df.dropna(
            subset=["timestamp_utc", "wind_kmh"]
        ).copy()

        # Exclude stations with conflicting duplicate wind measurements.
        duplicate_rows = valid[
            valid["timestamp_utc"].duplicated(keep=False)
        ]

        if not duplicate_rows.empty:

            conflicting = (
                duplicate_rows.groupby("timestamp_utc")["wind_kmh"]
                .nunique()
                .gt(1)
                .any()
            )

            if conflicting:
                continue

        valid = valid.drop_duplicates(
            subset=["timestamp_utc"],
            keep="first"
        )

        series = (
            valid.set_index("timestamp_utc")["wind_kmh"]
            .sort_index()
        )

        daily_median = series.resample("D").median()
        daily_count = series.resample("D").count()

        # Ignore incomplete days with fewer than 72 observations.
        daily_median = daily_median.where(daily_count >= 72)

        daily_wind[station_id] = daily_median

    if len(daily_wind) < 4:
        return flags

    wind = pd.concat(
        daily_wind,
        axis=1
    ).sort_index()

    # Compare each station against the other stations.
    for station_id in wind.columns:

        station_values = wind[station_id]

        peer_values = wind.drop(
            columns=station_id
        )

        peer_median = peer_values.median(axis=1)
        peer_count = peer_values.count(axis=1)

        valid_comparison = (
            (peer_count >= 3)
            & (peer_median > 0)
        )

        relative_wind = (
            station_values / peer_median
        ).where(valid_comparison)

        # Establish a baseline using the preceding seven days.
        baseline = (
            relative_wind.shift(1)
            .rolling(window=7, min_periods=4)
            .median()
        )

        # Flag a reduction of at least 50% relative to baseline.
        suspicious = (
            (relative_wind < baseline * 0.5)
            & baseline.notna()
        )

        suspicious_dates = relative_wind.index[
            suspicious.fillna(False)
        ]

        if len(suspicious_dates) < 2:
            continue

        # Retain only consecutive suspicious days.
        date_series = pd.Series(
            suspicious_dates,
            index=suspicious_dates
        )

        episode_ids = (
            date_series.diff() > pd.Timedelta(days=1)
        ).cumsum()

        for _, episode_dates in date_series.groupby(episode_ids):

            if len(episode_dates) < 2:
                continue

            start_date = episode_dates.iloc[0]
            end_date = episode_dates.iloc[-1]

            start = start_date
            end = end_date + pd.Timedelta(
                hours=23,
                minutes=50
            )

            observed_ratio = relative_wind.loc[
                episode_dates.index
            ].median()

            baseline_ratio = baseline.loc[
                episode_dates.index
            ].median()

            flags.append({
                "station_id": station_id,
                "channel": "wind_kmh",
                "start_utc": format_timestamp(start),
                "end_utc": format_timestamp(end),
                "issue": "sustained station-specific wind-speed reduction",
                "action": "keep",
                "note": (
                    f"Median relative wind speed fell to {observed_ratio:.2f} of the "
                    f"peer-station median against a preceding baseline of "
                    f"{baseline_ratio:.2f}, so preserve original values pending "
                    "instrument and calibration review."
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

    pressure_flags = detect_network_pressure_steps(stations)
    flags.extend(pressure_flags)

    wind_flags = detect_network_wind_changes(stations)
    flags.extend(wind_flags)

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
