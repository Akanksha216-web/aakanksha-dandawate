# Weather Network Data Quality Assessment

**Full Name:** Aakanksha Narayan Dandawate  
**Email:** aakankshadandawate@gmail.com  
**Video:** https://youtu.be/yBo2jhNNsoo 
**Run:** `python checker.py "ridgeline_data_pack (2)"`

## 1. Project Overview

This project evaluates the quality and reliability of weather station data collected across a network of automatic weather stations.

The checker identifies potential data-quality issues, including:

- Invalid timestamps, duplicate records and missing time intervals.
- Physically invalid relative humidity measurements.
- Station-specific pressure discontinuities compared with other stations.
- Sustained station-specific wind-speed reductions compared with peer stations and historical baselines.

The objective is to produce actionable flags that help determine which measurements can be used in a spring climate summary and which require further investigation.

## 2. Repository Structure

```text
aakanksha-dandawate/
│
├── ai_logs/
│   ├── README.md
│   └── session_transcript.md
│
├── analysis/
│   └── inspect_data.py
│
├── checker.py
├── flags.csv
├── DECISIONS.md
├── report.pdf
├── requirements.txt
├── README.md
└── .gitignore
```
### Key Files

- `checker.py`: Main Python script for checking weather station data quality.
- `flags.csv`: Generated report containing identified data-quality issues.
- `DECISIONS.md`: Documents investigation priorities, reasoning and decisions.
- `report.pdf`: Final weather network health report.
- `analysis/inspect_data.py`: Script used for inspecting and analysing the dataset.
- `ai_logs/`: Contains AI usage documentation and session transcript.
- `requirements.txt`: Lists the Python dependencies required to run the checker.
- `.gitignore`: Excludes local files and folders that should not be committed to the repository.

## 3. Prerequisites

- Python 3.14.2 (tested)
- pip (Python package installer)

## 4. Dependencies

- pandas
- matplotlib

## 5. Setup

Clone the repository:

```bash
git clone https://github.com/Akanksha216-web/aakanksha-dandawate.git
cd aakanksha-dandawate
```

Create and activate a virtual environment.

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 6. Running the Checker

Note: The assessment data pack is not included in this repository. Download or obtain the supplied data pack separately and extract it before running the checker.

The input data pack must contain a `data` directory with station CSV files.

Expected input structure:

```text
data_pack/
└── data/
    ├── S01.csv
    ├── S02.csv
    ├── S03.csv
    └── ...
```

Run the checker from the repository root:

```bash
python checker.py "<data_pack_folder>"
```

For example:

```powershell
python checker.py "ridgeline_data_pack (2)"
```

The checker discovers station CSV files, validates their required columns, performs the checks and generates `flags.csv` in the current working directory.

## 7. Output Format

The generated `flags.csv` contains the following columns:

| Column | Description |
|---|---|
| `station_id` | Identifier of the affected station |
| `channel` | Affected measurement column, `all`, or `metadata` |
| `start_utc` | Start of the identified issue |
| `end_utc` | End of the identified issue |
| `issue` | Description of the detected issue |
| `action` | Suggested action: `exclude`, `correct`, or `keep` |
| `note` | Evidence supporting the flag and recommended handling |

The checker preserves original measurements. Its flags are recommendations for review, not automatic modifications to the input data.
The repository includes flags.csv, containing the results generated from the supplied eight-station dataset. Running the checker with another data pack generates a new flags.csv in the current working directory, replacing the existing output.

## 8. Detection Approach

### Timestamp and record integrity
- Identifies unparseable timestamps.
- Detects duplicate timestamps.
- Distinguishes exact duplicate records from conflicting measurements.
- Identifies gaps exceeding the expected ten-minute recording interval.
- Does not interpolate missing observations.

### Physical range checks
- Identifies relative humidity saturation episodes.
- Flags episodes containing readings above 100%.
- Recommends excluding only individual readings above 100% from humidity analysis while preserving the original records.

### Network pressure comparison
- Calculates ten-minute pressure changes for individual stations.
- Compares each station's pressure change against the median change at other available stations.
- Flags unusually large station-specific changes for calibration review.

### Network wind comparison
- Calculates daily median wind speed.
- Excludes incomplete daily summaries from comparisons.
- Compares each station against the median of other stations.
- Uses a preceding seven-day relative baseline to identify sustained reductions.

## 9. Testing and Validation
The checker was executed against the supplied eight-station data pack.

**Original data pack results:**
- Stations loaded: 8
- Flags generated: 9

**Synthetic data testing:**

The checker was also tested using a synthetic data pack with a different number of stations and deliberately introduced anomalies, including a pressure discontinuity, a missing time interval and a sustained wind-speed reduction. The results were reviewed to check whether the detection logic adapted to the input data rather than relying on fixed station-specific values.

## 10. Limitations
- Pressure and wind thresholds are heuristic indicators and do not establish physical sensor failure.
- Network comparisons depend on the availability and quality of peer-station observations.
- GPS/NMEA clock alignment is investigated separately and is not automatically corrected by the checker.
- Exact duplicate records are candidates for deduplication; conflicting duplicate timestamps require further investigation.
- Missing measurements are not reconstructed or interpolated.
- Flags should be reviewed alongside maintenance records and other available evidence before making final data-use decisions.

## 11. Data Provenance
The supplied weather values are based on ERA5 reanalysis data accessed through the Open-Meteo archive API. The station names, locations, hardware descriptions and maintenance records are fictional elements of the assessment scenario.
The analysis therefore identifies data anomalies and consistency issues within the supplied dataset; it does not independently establish physical sensor failures.