import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

project_root = Path(__file__).resolve().parent.parent

file_path = project_root / "ridgeline_data_pack (2)" / "data" / "S01.csv"

print("File path:", file_path)
print("File exists:", file_path.exists())

dfS01 = pd.read_csv(file_path)

# Convert timestamp strings into datetime objects
dfS01["timestamp_utc"] = pd.to_datetime(
    dfS01["timestamp_utc"],
    format="%Y-%m-%d %H:%M",
    errors="coerce",
    utc=True
)

print("\n--- TIMESTAMP AUDIT ---")

print("Invalid timestamps:", dfS01["timestamp_utc"].isna().sum())

print("Duplicate timestamps:", dfS01["timestamp_utc"].duplicated().sum())

print("Chronologically ordered:", dfS01["timestamp_utc"].is_monotonic_increasing)

# Calculate the difference between consecutive timestamps
time_diffs = dfS01["timestamp_utc"].diff().dropna()

print("\nTime interval distribution:")
print(time_diffs.value_counts().sort_index())

print("\n--- FIRST 5 ROWS ---")
print(dfS01.head())

print("\n--- LAST 5 ROWS ---")
print(dfS01.tail())

print("\n--- DATASET SHAPE ---")
print(dfS01.shape)

print("\n--- COLUMN NAMES ---")
print(dfS01.columns.tolist())

print("\n--- DATA TYPES AND NON-NULL COUNTS ---")
dfS01.info()

print("\n--- NUMERICAL SUMMARY ---")
print(dfS01.describe())



data_dir = project_root / "ridgeline_data_pack (2)" / "data"

print("\n========== ALL STATION TIMESTAMP AUDIT ==========")

for csv_file in sorted(data_dir.glob("S*.csv")):

    df = pd.read_csv(csv_file, usecols=["timestamp_utc"])

    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"],
        format="%Y-%m-%d %H:%M",
        errors="coerce",
        utc=True
    )

    timestamps = df["timestamp_utc"]
    intervals = timestamps.diff().dropna()

    print(f"\nStation: {csv_file.stem}")
    print("Records:", len(df))
    print("Invalid timestamps:", timestamps.isna().sum())
    print("Duplicate timestamps:", timestamps.duplicated().sum())
    print("Chronologically ordered:", timestamps.is_monotonic_increasing)
    print("Expected 10-minute intervals:",
          (intervals == pd.Timedelta(minutes=10)).sum())
    print("Irregular intervals:",
          (intervals != pd.Timedelta(minutes=10)).sum())




print("\n========== DUPLICATE TIMESTAMP INVESTIGATION ==========")

for station in ["S06", "S08"]:

    file_path = data_dir / f"{station}.csv"

    df = pd.read_csv(file_path)

    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"],
        format="%Y-%m-%d %H:%M",
        errors="coerce",
        utc=True
    )

    timestamps = df["timestamp_utc"]
    intervals = timestamps.diff()

    print(f"\nSTATION: {station}")

    print("Total records:", len(df))
    print("Unique timestamps:", timestamps.nunique())

    print("\nDuplicate timestamp frequencies:")
    print(
        timestamps[timestamps.duplicated(keep=False)]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\nActual interval distribution:")
    print(intervals.value_counts().sort_index().to_string())

    print("\nRows with irregular intervals:")

    irregular = intervals[
        intervals.notna()
        & (intervals != pd.Timedelta(minutes=10))
    ]

    for idx in irregular.index:
        print(
            f"Row {idx}: "
            f"Previous={timestamps.iloc[idx - 1]}, "
            f"Current={timestamps.iloc[idx]}, "
            f"Difference={intervals.iloc[idx]}"
        )





print("\n========== DUPLICATE RECORD CONTENT CHECK ==========")

measurement_cols = [
    "temp_c", "rh_pct", "pressure_hpa",
    "wind_kmh", "wind_dir_deg", "rain_mm", "ghi_wm2"
]

for station in ["S06", "S08"]:

    df = pd.read_csv(data_dir / f"{station}.csv")

    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"],
        format="%Y-%m-%d %H:%M",
        errors="coerce",
        utc=True
    )

    duplicate_rows = df[
        df["timestamp_utc"].duplicated(keep=False)
    ]

    grouped = duplicate_rows.groupby("timestamp_utc")[measurement_cols]

    # Check whether each repeated timestamp has identical measurements
    unique_counts = grouped.nunique(dropna=False)

    identical_groups = unique_counts.le(1).all(axis=1)

    print(f"\nStation: {station}")
    print("Duplicate timestamp groups:", len(unique_counts))
    print("Groups with identical measurements:", identical_groups.sum())
    print("Groups with different measurements:", (~identical_groups).sum())

    print("\nSample duplicated records:")
    print(
        duplicate_rows.head(6).to_string(index=False)
    )



print("\n========== S06 DUPLICATE PAIR INVESTIGATION ==========")

df = pd.read_csv(data_dir / "S06.csv")

df["timestamp_utc"] = pd.to_datetime(
    df["timestamp_utc"],
    format="%Y-%m-%d %H:%M",
    errors="coerce",
    utc=True
)

# Preserve the original CSV row number for traceability
df["source_row"] = df.index + 2

measurement_cols = [
    "temp_c", "rh_pct", "pressure_hpa",
    "wind_kmh", "wind_dir_deg", "rain_mm", "ghi_wm2"
]

duplicate_rows = df[
    df["timestamp_utc"].duplicated(keep=False)
]

for timestamp, group in duplicate_rows.groupby("timestamp_utc", sort=True):

    print(f"\nTimestamp: {timestamp}")

    print(
        group[["source_row"] + measurement_cols]
        .to_string(index=False)
    )




print("\n========== S06 TIMEZONE TRANSITION ==========")

df = pd.read_csv(data_dir / "S06.csv")

df["timestamp_utc"] = pd.to_datetime(
    df["timestamp_utc"],
    format="%Y-%m-%d %H:%M",
    errors="coerce",
    utc=True
)

# Show records around the original and repeated blocks
for timestamp in [
    "2025-03-24 09:50",
    "2025-03-24 10:10",
    "2025-03-24 10:20",
    "2025-03-24 15:50",
    "2025-03-24 16:00"
]:
    target = pd.Timestamp(timestamp, tz="UTC")

    print(f"\nTimestamp: {timestamp}")

    print(
        df[df["timestamp_utc"] == target].to_string(index=True)
    )



print("\n========== S06 POST-REBOOT TIMELINE ==========")

df = pd.read_csv(data_dir / "S06.csv")

df["timestamp_utc"] = pd.to_datetime(
    df["timestamp_utc"],
    format="%Y-%m-%d %H:%M",
    errors="coerce",
    utc=True
)

# Locate the first repeated timestamp
first_duplicate_index = df[
    df["timestamp_utc"].duplicated(keep="first")
].index[0]

print("First repeated timestamp index:", first_duplicate_index)

print("\nRecords before and after the transition:")

start = max(0, first_duplicate_index - 5)
end = first_duplicate_index + 10

print(
    df.iloc[start:end].to_string(index=True)
)

print("\nLast 10 records:")

print(df.tail(10).to_string(index=True))




print("\n========== S06 PROPOSED TIMESTAMP CORRECTION ==========")

df = pd.read_csv(data_dir / "S06.csv")

df["timestamp_utc"] = pd.to_datetime(
    df["timestamp_utc"],
    format="%Y-%m-%d %H:%M",
    errors="coerce",
    utc=True
)

# Identify the beginning of the second timestamp sequence
first_duplicate_index = df[
    df["timestamp_utc"].duplicated(keep="first")
].index[0]

# Preserve original timestamps and create a separate corrected column
df["timestamp_corrected_utc"] = df["timestamp_utc"]

# Apply the proposed six-hour correction only after the transition
df.loc[
    first_duplicate_index:, "timestamp_corrected_utc"
] += pd.Timedelta(hours=6)

corrected = df["timestamp_corrected_utc"]

print("First corrected timestamp:", corrected.iloc[0])
print("Last corrected timestamp:", corrected.iloc[-1])

print("Duplicate timestamps:", corrected.duplicated().sum())

print("Chronologically ordered:", corrected.is_monotonic_increasing)

intervals = corrected.diff().dropna()

print("\nCorrected interval distribution:")
print(intervals.value_counts().sort_index())

print("\nCorrected transition:")
print(
    df.iloc[first_duplicate_index - 3:first_duplicate_index + 5][
        ["timestamp_utc", "timestamp_corrected_utc"]
    ].to_string(index=True)
)




corrected = df["timestamp_corrected_utc"]

print("\n========== S06 CORRECTION VALIDATION ==========")

print("First timestamp:", corrected.iloc[0])
print("Last timestamp:", corrected.iloc[-1])

print("Duplicate timestamps:", corrected.duplicated().sum())

print("Chronologically ordered:",
      corrected.is_monotonic_increasing)

intervals = corrected.diff().dropna()

print("\nInterval distribution:")
print(intervals.value_counts().sort_index())

print("Unexpected intervals:",
      (intervals != pd.Timedelta(minutes=10)).sum())




print("\n========== S08 DUPLICATE INVESTIGATION ==========")

dfS08 = pd.read_csv(data_dir / "S08.csv")

dfS08["timestamp_utc"] = pd.to_datetime(
    dfS08["timestamp_utc"],
    format="%Y-%m-%d %H:%M",
    errors="coerce",
    utc=True
)

duplicate_mask = dfS08["timestamp_utc"].duplicated(keep=False)
duplicates = dfS08[duplicate_mask].copy()

print("Total records:", len(dfS08))
print("Rows with duplicate timestamps:", len(duplicates))
print("Unique duplicated timestamps:",
      duplicates["timestamp_utc"].nunique())

print("\nDuplicated timestamp range:")
print("Start:", duplicates["timestamp_utc"].min())
print("End:", duplicates["timestamp_utc"].max())

measurement_columns = [
    "temp_c", "rh_pct", "pressure_hpa",
    "wind_kmh", "wind_dir_deg", "rain_mm", "ghi_wm2"
]

print("\nAre duplicate records identical across measurements?",
      duplicates.groupby("timestamp_utc")[measurement_columns]
      .nunique()
      .eq(1)
      .all()
      .all())

print("\nFirst 5 duplicated records:")
print(duplicates.head().to_string(index=False))



print("\n========== S08 MISSING TIMESTAMP INVESTIGATION ==========")

timestamps = (
    dfS08["timestamp_utc"]
    .dropna()
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

intervals = timestamps.diff()

gap_indices = intervals[
    intervals > pd.Timedelta(minutes=10)
].index

print("Unique timestamps:", len(timestamps))
print("Number of gaps:", len(gap_indices))

for idx in gap_indices:
    previous_time = timestamps.iloc[idx - 1]
    next_time = timestamps.iloc[idx]
    gap_duration = next_time - previous_time

    missing_intervals = (
        gap_duration / pd.Timedelta(minutes=10)
    ) - 1

    print("\nGap detected:")
    print("Last timestamp before gap:", previous_time)
    print("First timestamp after gap:", next_time)
    print("Gap duration:", gap_duration)
    print("Missing 10-minute records:", int(missing_intervals))




print("\n========== S08 EXACT DUPLICATE VALIDATION ==========")

print("Completely duplicated rows:", dfS08.duplicated().sum())

dfS08_candidate = dfS08.drop_duplicates(keep="first").copy()

print("\n========== S08 CLEAN CANDIDATE ==========")
print("Original rows:", len(dfS08))
print("Candidate rows:", len(dfS08_candidate))
print("Remaining duplicate timestamps:",
      dfS08_candidate["timestamp_utc"].duplicated().sum())
print("Chronologically ordered:",
      dfS08_candidate["timestamp_utc"].is_monotonic_increasing)

print("First timestamp:",
      dfS08_candidate["timestamp_utc"].min())

print("Last timestamp:",
      dfS08_candidate["timestamp_utc"].max())




print("\n========== S08 CANDIDATE INTERVAL VALIDATION ==========")

candidate_times = (
    dfS08_candidate["timestamp_utc"]
    .sort_values()
    .reset_index(drop=True)
)

candidate_intervals = candidate_times.diff().dropna()

print("Ten-minute intervals:",
      (candidate_intervals == pd.Timedelta(minutes=10)).sum())

print("Unexpected intervals:",
      (candidate_intervals != pd.Timedelta(minutes=10)).sum())

print("\nInterval distribution:")
print(candidate_intervals.value_counts().sort_index())


print("\n========== S05 HUMIDITY INVESTIGATION ==========")

dfS05 = pd.read_csv(data_dir / "S05.csv")

dfS05["timestamp_utc"] = pd.to_datetime(
    dfS05["timestamp_utc"],
    format="%Y-%m-%d %H:%M",
    errors="coerce",
    utc=True
)

print("Total records:", len(dfS05))

print("\nHumidity statistics:")
print(dfS05["rh_pct"].describe())

print("\nHumidity value counts:")
print(dfS05["rh_pct"].value_counts().head(15))

print("\nRecords with 100% humidity:",
      (dfS05["rh_pct"] == 100).sum())

print("Percentage of records at 100%:",
      (dfS05["rh_pct"] == 100).mean() * 100)



print("\n========== S05 HUMIDITY RUN INVESTIGATION ==========")

dfS05 = dfS05.sort_values("timestamp_utc").reset_index(drop=True)

# Identify consecutive records with humidity >= 100%
dfS05["high_humidity"] = dfS05["rh_pct"] >= 100

# Assign a group whenever the condition changes
dfS05["humidity_group"] = (
    dfS05["high_humidity"] !=
    dfS05["high_humidity"].shift()
).cumsum()

high_runs = (
    dfS05[dfS05["high_humidity"]]
    .groupby("humidity_group")
    .agg(
        start=("timestamp_utc", "min"),
        end=("timestamp_utc", "max"),
        records=("rh_pct", "size"),
        min_rh=("rh_pct", "min"),
        max_rh=("rh_pct", "max")
    )
    .sort_values("records", ascending=False)
)

print("Number of consecutive high-humidity runs:",
      len(high_runs))

print("\nLongest high-humidity runs:")
print(high_runs.head(15).to_string())



print("\n========== S05 DOMINANT HUMIDITY EPISODE ==========")

episode = dfS05[
    (dfS05["timestamp_utc"] >= "2025-03-07 09:00:00+00:00") &
    (dfS05["timestamp_utc"] <= "2025-03-11 01:00:00+00:00")
].copy()

print("Records in episode:", len(episode))

print("\nHumidity value distribution:")
print(episode["rh_pct"].value_counts().sort_index())

print("\nDaily humidity summary:")
episode["date"] = episode["timestamp_utc"].dt.date

print(
    episode.groupby("date").agg(
        records=("rh_pct", "size"),
        min_rh=("rh_pct", "min"),
        max_rh=("rh_pct", "max"),
        mean_rh=("rh_pct", "mean"),
        exact_100=("rh_pct", lambda x: (x == 100).sum()),
        above_100=("rh_pct", lambda x: (x > 100).sum()),
        mean_temp=("temp_c", "mean"),
        mean_ghi=("ghi_wm2", "mean")
    ).to_string()
)



print("\n========== S05 HUMIDITY ANOMALY BOUNDARIES ==========")

columns = [
    "timestamp_utc",
    "temp_c",
    "rh_pct",
    "pressure_hpa",
    "wind_kmh",
    "ghi_wm2"
]

print("\n--- Before and during onset: March 7 ---")

print(
    dfS05.loc[
        (dfS05["timestamp_utc"] >= "2025-03-07 08:30:00+00:00") &
        (dfS05["timestamp_utc"] <= "2025-03-07 10:30:00+00:00"),
        columns
    ].to_string(index=False)
)

print("\n--- Before and after recovery: March 11 ---")

print(
    dfS05.loc[
        (dfS05["timestamp_utc"] >= "2025-03-11 00:00:00+00:00") &
        (dfS05["timestamp_utc"] <= "2025-03-11 02:00:00+00:00"),
        columns
    ].to_string(index=False)
)


print("\n========== S05 CROSS-STATION COMPARISON ==========")

comparison_start = "2025-03-08 00:00:00+00:00"
comparison_end = "2025-03-11 00:00:00+00:00"

for station in ["S04", "S05", "S06"]:

    if station == "S05":
        station_df = dfS05.copy()
    else:
        station_df = pd.read_csv(data_dir / f"{station}.csv")

        station_df["timestamp_utc"] = pd.to_datetime(
            station_df["timestamp_utc"],
            format="%Y-%m-%d %H:%M",
            errors="coerce",
            utc=True
        )

    period = station_df[
        (station_df["timestamp_utc"] >= comparison_start) &
        (station_df["timestamp_utc"] <= comparison_end)
    ]

    print(f"\n{station}")
    print("Records:", len(period))
    print("Mean RH:", period["rh_pct"].mean())
    print("Minimum RH:", period["rh_pct"].min())
    print("Maximum RH:", period["rh_pct"].max())
    print("Readings above 100%:", (period["rh_pct"] > 100).sum())
    print("Mean temperature:", period["temp_c"].mean())



print("\n========== S05 HUMIDITY QUALITY FLAGS ==========")

# Flag physically out-of-range humidity values
dfS05["rh_out_of_range"] = ~dfS05["rh_pct"].between(0, 100)

# Flag the sustained anomalous episode
dfS05["rh_suspect_episode"] = (
    (dfS05["timestamp_utc"] >= "2025-03-07 19:10:00+00:00") &
    (dfS05["timestamp_utc"] <= "2025-03-11 00:00:00+00:00")
)

print("Out-of-range humidity records:",
      dfS05["rh_out_of_range"].sum())

print("Records in sustained suspicious episode:",
      dfS05["rh_suspect_episode"].sum())

print("Out-of-range records within episode:",
      (
          dfS05["rh_out_of_range"] &
          dfS05["rh_suspect_episode"]
      ).sum())

print("\nFlagged episode summary:")
print(
    dfS05.loc[
        dfS05["rh_suspect_episode"],
        ["timestamp_utc", "rh_pct", "rh_out_of_range"]
    ].agg({
        "timestamp_utc": ["min", "max"],
        "rh_pct": ["min", "max", "mean"],
        "rh_out_of_range": ["sum"]
    })
)


# Load S02 weather data
dfS02 = pd.read_csv(data_dir / "S02.csv")

dfS02["timestamp_utc"] = pd.to_datetime(
    dfS02["timestamp_utc"],
    utc=True
)

print("\n========== S02 PRESSURE INVESTIGATION ==========")

# Inspect all S02 readings for 21 March
s02_day = dfS02[
    dfS02["timestamp_utc"].dt.date ==
    pd.Timestamp("2025-03-21").date()
].copy()

print("Records on 21 March:", len(s02_day))

print("\nPressure summary:")
print(s02_day["pressure_hpa"].describe())

print("\nHourly pressure summary:")
print(
    s02_day.groupby(
        s02_day["timestamp_utc"].dt.hour
    )["pressure_hpa"].agg(
        ["count", "mean", "min", "max"]
    )
)

print("\nPressure readings around the suspected maintenance date:")
print(
    s02_day[
        ["timestamp_utc", "pressure_hpa"]
    ].to_string(index=False)
)


print("\n========== S02 PRESSURE SHIFT: CROSS-STATION CHECK ==========")

from pathlib import Path
import pandas as pd

comparison_time_before = pd.Timestamp("2025-03-21 17:10:00", tz="UTC")
comparison_time_after = pd.Timestamp("2025-03-21 17:20:00", tz="UTC")

for station in [f"S{i:02d}" for i in range(1, 9)]:

    station_df = pd.read_csv(data_dir / f"{station}.csv")

    station_df["timestamp_utc"] = pd.to_datetime(
        station_df["timestamp_utc"],
        utc=True
    )

    before = station_df.loc[
        station_df["timestamp_utc"] == comparison_time_before,
        "pressure_hpa"
    ]

    after = station_df.loc[
        station_df["timestamp_utc"] == comparison_time_after,
        "pressure_hpa"
    ]

    if len(before) == 1 and len(after) == 1:
        change = after.iloc[0] - before.iloc[0]

        print(
            f"{station}: "
            f"17:10={before.iloc[0]:.2f}, "
            f"17:20={after.iloc[0]:.2f}, "
            f"Change={change:+.2f} hPa"
        )
    else:
        print(
            f"{station}: Missing or duplicate readings "
            f"(17:10 count={len(before)}, 17:20 count={len(after)})"
        )


print("\n========== S02 PRESSURE LEVEL COMPARISON ==========")

before_window = dfS02[
    (dfS02["timestamp_utc"] >= "2025-03-21 15:20:00+00:00") &
    (dfS02["timestamp_utc"] <= "2025-03-21 17:10:00+00:00")
]

after_window = dfS02[
    (dfS02["timestamp_utc"] >= "2025-03-21 17:20:00+00:00") &
    (dfS02["timestamp_utc"] <= "2025-03-21 19:10:00+00:00")
]

print("\nBefore suspected transition:")
print(before_window["pressure_hpa"].describe())

print("\nAfter suspected transition:")
print(after_window["pressure_hpa"].describe())

print("\nMedian pressure difference:")
print(
    after_window["pressure_hpa"].median()
    - before_window["pressure_hpa"].median()
)


print("\n========== S02 DAILY PRESSURE TREND ==========")

s02_period = dfS02[
    (dfS02["timestamp_utc"] >= "2025-03-19 00:00:00+00:00") &
    (dfS02["timestamp_utc"] < "2025-03-24 00:00:00+00:00")
].copy()

s02_period["date"] = s02_period["timestamp_utc"].dt.date

daily_pressure = s02_period.groupby("date")["pressure_hpa"].agg(
    ["count", "mean", "median", "min", "max", "std"]
)

print(daily_pressure.to_string())

print("\n========== S02 PRESSURE AFTER TRANSITION ==========")

transition_period = dfS02[
    (dfS02["timestamp_utc"] >= "2025-03-21 16:30:00+00:00") &
    (dfS02["timestamp_utc"] <= "2025-03-22 06:00:00+00:00")
].copy()

transition_period["hour"] = (
    transition_period["timestamp_utc"].dt.floor("h")
)

print(
    transition_period.groupby("hour")["pressure_hpa"]
    .agg(["count", "mean", "min", "max"])
    .to_string()
)




print("\n========== S02 PRESSURE TREND: NETWORK COMPARISON ==========")

station_hourly = {}

for station in [f"S{i:02d}" for i in range(1, 9)]:

    temp_df = pd.read_csv(data_dir / f"{station}.csv")

    temp_df["timestamp_utc"] = pd.to_datetime(
        temp_df["timestamp_utc"],
        utc=True
    )

    period = temp_df[
        (temp_df["timestamp_utc"] >= "2025-03-21 17:00:00+00:00") &
        (temp_df["timestamp_utc"] <= "2025-03-22 06:59:00+00:00")
    ].copy()

    period["hour"] = period["timestamp_utc"].dt.floor("h")

    station_hourly[station] = (
        period.groupby("hour")["pressure_hpa"].mean()
    )

hourly_comparison = pd.DataFrame(station_hourly)

print("\nHourly mean pressure:")
print(hourly_comparison.round(2).to_string())

print("\nChange from 17:00 UTC:")
hourly_change = hourly_comparison.subtract(
    hourly_comparison.iloc[0]
)

print(hourly_change.round(2).to_string())


print("\n========== S02 PRESSURE: NETWORK-ADJUSTED CHANGE ==========")

station_data = {}

start_time = pd.Timestamp("2025-03-21 17:00:00", tz="UTC")
end_time = pd.Timestamp("2025-04-11 23:50:00", tz="UTC")

for station in [f"S{i:02d}" for i in range(1, 9)]:

    temp_df = pd.read_csv(data_dir / f"{station}.csv")

    temp_df["timestamp_utc"] = pd.to_datetime(
        temp_df["timestamp_utc"],
        utc=True
    )

    # Restrict data to the investigation period
    temp_df = temp_df[
        (temp_df["timestamp_utc"] >= start_time) &
        (temp_df["timestamp_utc"] <= end_time)
    ].copy()

    # Identify timestamps that occur more than once
    duplicate_mask = temp_df["timestamp_utc"].duplicated(keep=False)

    duplicate_count = duplicate_mask.sum()

    print(
        f"{station}: rows in duplicate timestamp groups = "
        f"{duplicate_count}"
    )

    # Exclude all records belonging to ambiguous timestamp groups
    temp_df = temp_df[~duplicate_mask].copy()

    # Set timestamp as index
    station_data[station] = (
        temp_df.set_index("timestamp_utc")["pressure_hpa"]
    )

pressure_matrix = pd.DataFrame(station_data)

baseline_time = pd.Timestamp(
    "2025-03-21 17:10:00",
    tz="UTC"
)

baseline_values = pressure_matrix.loc[baseline_time]

pressure_changes = pressure_matrix.subtract(baseline_values)

other_station_changes = pressure_changes.drop(
    columns="S02"
).median(axis=1)

s02_adjusted_change = (
    pressure_changes["S02"] - other_station_changes
)

result = pd.DataFrame({
    "S02_change": pressure_changes["S02"],
    "other_stations_median_change": other_station_changes,
    "S02_adjusted_change": s02_adjusted_change
})

selected_times = pd.to_datetime([
    "2025-03-21 17:10:00",
    "2025-03-21 17:20:00",
    "2025-03-21 18:10:00",
    "2025-03-21 19:10:00",
    "2025-03-21 20:10:00",
    "2025-03-21 21:10:00",
    "2025-03-21 22:10:00",
    "2025-03-21 23:10:00",
    "2025-03-22 00:10:00",
    "2025-03-22 02:10:00",
    "2025-03-22 04:10:00",
    "2025-03-22 06:10:00"
], utc=True)

print("\nNetwork-adjusted pressure changes:")
print(result.loc[selected_times].round(2).to_string())



print("\n========== S02 DAILY NETWORK-ADJUSTED PRESSURE ==========")

adjusted_daily = s02_adjusted_change.loc[
    s02_adjusted_change.index >=
    pd.Timestamp("2025-03-21 17:20:00", tz="UTC")
].resample("D").agg(
    ["count", "mean", "median", "min", "max"]
)

print(adjusted_daily.round(2).to_string())




event_time = pd.Timestamp("2025-03-21 17:20:00", tz="UTC")

plt.figure(figsize=(12, 5))

plt.plot(
    dfS02["timestamp_utc"],
    dfS02["pressure_hpa"],
    linewidth=0.8
)

plt.axvline(
    event_time,
    linestyle="--",
    label="Observed pressure transition"
)

plt.title("S02 Pressure Over Time")
plt.xlabel("Timestamp (UTC)")
plt.ylabel("Pressure (hPa)")
plt.legend()
plt.tight_layout()
plt.show()




print("\n========== S02 PRESSURE: DAILY ADJUSTED DIFFERENCE ==========")
daily_detail = (
    result.loc[
        result.index > baseline_time,
        "S02_adjusted_change"
    ]
    .resample("D")
    .agg(["count", "median", "min", "max"])
)

print(daily_detail.to_string())

print("\n========== S02 PRESSURE: HOURLY ADJUSTED DIFFERENCE ==========")

hourly_adjusted = (
    result["S02_adjusted_change"]
    .resample("h")
    .agg(["count", "median", "min", "max"])
)

print(hourly_adjusted.to_string())

print("\n========== S02 PRESSURE: DAILY ADJUSTED DIFFERENCE ==========")

daily_adjusted = (
    result.loc[
        result.index > baseline_time,
        "S02_adjusted_change"
    ]
    .resample("D")
    .agg(["count", "median", "min", "max"])
)

print(daily_adjusted.round(2).to_string())





plt.figure(figsize=(12, 5))

plt.plot(
    result.index,
    result["S02_adjusted_change"],
    linewidth=0.8
)

plt.axhline(
    0,
    linestyle="--",
    label="Zero reference"
)

plt.axvline(
    event_time,
    linestyle=":",
    label="Observed pressure transition"
)

plt.title("S02 Network-Adjusted Pressure Difference")
plt.xlabel("Timestamp (UTC)")
plt.ylabel("Adjusted pressure difference (hPa)")
plt.legend()
plt.tight_layout()
plt.show()


zoom_start = pd.Timestamp("2025-03-21 15:00:00", tz="UTC")
zoom_end = pd.Timestamp("2025-03-21 20:00:00", tz="UTC")

zoom_data = dfS02[
    (dfS02["timestamp_utc"] >= zoom_start) &
    (dfS02["timestamp_utc"] <= zoom_end)
]

plt.figure(figsize=(12, 5))

plt.plot(
    zoom_data["timestamp_utc"],
    zoom_data["pressure_hpa"],
    marker="o",
    markersize=3
)

plt.axvline(
    event_time,
    linestyle="--",
    label="Observed transition"
)

plt.title("S02 Pressure Around 21 March Transition")
plt.xlabel("Timestamp (UTC)")
plt.ylabel("Pressure (hPa)")
plt.xticks(rotation=45)
plt.legend()
plt.tight_layout()
plt.show()


# S07 WIND INVESTIGATION

dfS07 = pd.read_csv(data_dir / "S07.csv")

dfS07["timestamp_utc"] = pd.to_datetime(
    dfS07["timestamp_utc"],
    utc=True
)

event_start = pd.Timestamp("2025-03-19 00:00:00", tz="UTC")
event_end = pd.Timestamp("2025-04-02 00:00:00", tz="UTC")

s07_window = dfS07[
    (dfS07["timestamp_utc"] >= event_start) &
    (dfS07["timestamp_utc"] <= event_end)
].copy()

print("\n========== S07 WIND SPEED ==========")

print(
    s07_window.groupby(
        s07_window["timestamp_utc"].dt.date
    )["wind_kmh"].agg(
        ["count", "mean", "median", "std", "min", "max"]
    )
)

print("\n========== S07 WIND DIRECTION ==========")

print(
    s07_window.groupby(
        s07_window["timestamp_utc"].dt.date
    )["wind_dir_deg"].agg(
        ["count", "mean", "median", "std", "min", "max"]
    )
)


# S07: CROSS-STATION WIND SPEED COMPARISON

station_wind = {}

for station in [f"S{i:02d}" for i in range(1, 9)]:

    temp_df = pd.read_csv(data_dir / f"{station}.csv")

    temp_df["timestamp_utc"] = pd.to_datetime(
        temp_df["timestamp_utc"],
        utc=True
    )

    temp_df = temp_df[
        (temp_df["timestamp_utc"] >= event_start) &
        (temp_df["timestamp_utc"] <= event_end)
    ].copy()

    station_wind[station] = (
    temp_df.groupby("timestamp_utc")["wind_kmh"].median()
    )

wind_matrix = pd.DataFrame(station_wind)

print("\n========== CROSS-STATION DAILY WIND SPEED ==========")

print(
    wind_matrix.resample("D").median().round(2)
)