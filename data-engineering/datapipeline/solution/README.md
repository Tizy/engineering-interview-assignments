# F1 Stats Pipeline

This repository contains a Python pipeline that transforms provided `races.csv` and `results.csv` files into per-year JSON stats files. For each race in `races.csv` the pipeline produces a JSON object containing:

- Race Name
- Race Round (numeric)
- Race Datetime (ISO-like format `YYYY-MM-DDTHH:MM:SS.000`, UTC)
- Race Winning driverId (numeric when possible, otherwise null)
- Race Fastest Lap (string formatted `MM:SS.s`)

One JSON file is produced per year and written to the `results/` folder with the filename `stats_{year}.json`.

Stretch goals implemented:
- Unit tests for core functions using `pytest`
- Short notes about cloud deployment considerations (below)

## Project Structure

```
solution/
├── src/
│   ├── main.py               # Entry point for the pipeline
│   └── pipeline/
│       ├── __init__.py
│       ├── config/
│       │   ├── __init__.py
│       │   └── schema.py     # Data schema definitions
│       ├── etl/
│       │   ├── __init__.py
│       │   ├── extract.py    # CSV reading utilities
│       │   ├── transform.py  # Data transformation and stats generation
│       │   └── load.py       # JSON writing utilities
│       ├── logger/
│       │   ├── __init__.py
│       │   └── logging.py    # Logging configuration
│       └── utils/
│           ├── __init__.py
│           └── utils.py      # Helper functions (datetime, directories)
├── tests/
│   └── test_pipeline.py      # Comprehensive test suite
└── README.md                 # This file
```

## ## Requirements
- Python 3.8+
- pandas (for data manipulation)
- pytest (for running tests)

Install dependencies:
```bash
pip install pandas pytest
```

## How to run
1. Put the source CSV files in a folder called `source-data` at repository root, containing:
   - `races.csv`
   - `results.csv`

2. From the datapipeline directory run the pipeline:
```
python solution/src/main.py --source-data source-data --results results
```
Both `--source-data` and `--results` arguments are optional and default to `source-data` and `results` respectively. You can also run with defaults:

This will create a `results/` folder (if not present) and write `stats_{year}.json` files into it.

## Running tests
From the solution directory:
```bash
python -m pytest -v
```

## Notes on how this works
- If race time is missing in `races.csv`, the pipeline uses `00:00:00` as the default time
- The fastest lap is calculated as the minimum lap time across all drivers for each race
- If no lap times are present for a race, the `Race Fastest Lap` field is set to `'N/A'`
- If no driver has won the race, the Race Winning driverId is set to null.
- Datetime strings are formatted as ISO-8601 with milliseconds (e.g., `2024-07-07T14:00:00.000`)
- The pipeline handles single-digit hours and minutes in time values (e.g., `9:5` → `09:05:00`)
- All code includes comprehensive inline documentation and comments explaining the logic
- There are no duplicated races in `races.csv`

## Architecture Overview

### Main Pipeline (`src/main.py`)
- Entry point that parses command-line arguments
- Orchestrates the data processing workflow
- Handles logging and error reporting
- Configurable source and output directories

### Extract Module (`pipeline/etl/extract.py`)
- `read_csv()`: Generic CSV reader with dtype mapping and error handling
- Reads source data from CSV files

### Load Module (`pipeline/etl/load.py`)
- `write_json()`: JSON writer with proper formatting and error handling
- Writes processed data to JSON output files

### Transformation Module (`pipeline/etl/transform.py`)
- `build_yearly_stats()`: Core transformation function that:
  - Filters race winners (position == 1)
  - Calculates fastest lap times per race
  - Merges race with winners and fastest lap data
  - Formats output fields for JSON
  - Groups records by year

### Utilities Module (`pipeline/utils/utils.py`)
- `time_to_seconds()`: Converts time strings (MM:SS.s format) to total seconds as float
- `seconds_to_time_str()`: Converts seconds back to time string format (MM:SS.s) with leading zero formatting
- `build_race_datetimes()`: Converts date and time columns to ISO-8601 format
- `ensure_results_dir()`: Creates output directory if it doesn't exist

### Schema Configuration (`pipeline/config/schema.py`)
- Data schema definitions and validation rules
- Column type mappings for CSV parsing

### Logger Module (`pipeline/logger/logging.py`)
- `setup_logger()`: Configures logging with INFO level, timestamp formatting, and console output
- Provides consistent logging across the pipeline for debugging and monitoring

### Test Suite (`test_pipeline.py`)
Comprehensive test coverage including:
- Unit tests for all modules (I/O, utils, transform)
- Edge case testing (missing data, empty inputs, ties)
- Integration test for full pipeline execution
- Pytest fixtures for reusable test data

Test Coverage
The test suite includes comprehensive unit tests for all core pipeline components:

- **Data I/O Tests**: 
  - `test_read_csv_success`: Verifies CSV reading with proper dtype mapping
  - `test_read_csv_missing_file`: Tests error handling for missing files (expects RuntimeError)
  - `test_write_json_success`: Validates JSON output writing functionality

- **Utility Function Tests**: 
  - `test_time_to_seconds`: Tests conversion of time strings (MM:SS.s format) to total seconds, including edge cases with zero minutes, multiple digit minutes, and None/empty string handling
  - `test_seconds_to_time_str`: Tests conversion of seconds back to time string format (MM:SS.s) with proper leading zero formatting for minutes
  - `test_build_race_datetimes`: Tests datetime string generation from race date and time columns, including proper handling of missing time values (defaults to midnight) and single-digit hour/minute formatting
  - `test_ensure_results_dir`: Verifies that the results directory is created if it doesn't exist

- **Transform Tests** - Validate the main `build_yearly_stats` function:
  - `test_single_race_normal_case`: Tests processing of a single race with winner and fastest lap, verifying all output fields
  - `test_missing_fastest_lap`: Handles races where fastest lap time is missing (expects 'N/A') and time defaults to midnight
  - `test_fastest_lap_different_driver`: Tests scenario where the race winner and fastest lap holder are different drivers
  - `test_tie_fastest_lap_times`: Tests scenarios where multiple drivers have identical fastest lap times
  - `test_multiple_years`: Validates correct grouping of races across different years (2024 and 2025)
  - `test_race_with_no_winner`: Tests races where no driver has position 1 (winner field becomes None, but race still appears in output)
  - `test_empty_input`: Tests pipeline with completely empty input DataFrames (expects empty dictionary)

- **End-to-End Integration Test**:
  - `test_main_end_to_end`: Full pipeline test that creates temporary CSV files, invokes the main function with command-line arguments using monkeypatch, and verifies the complete JSON output including all expected fields

- **Test Fixtures**: 
  - `tmp_dir`: Provides temporary directory for file operations
  - `sample_races_df`: Sample races with various time formats (including None and single-digit times)

All tests use pytest features including fixtures, parametrization, and monkeypatch to ensure clean, maintainable test code with comprehensive coverage of happy paths, edge cases, and error conditions.

Cloud deployment notes 
- Provider: AWS 
  - Store source CSVs in an S3 bucket. Use S3 events (PUT) to trigger a Lambda or Step Functions workflow to run the pipeline for newly uploaded data.
  - For larger datasets consider AWS Glue (serverless ETL).
  - Output stats are written back to S3 (e.g., `s3://<bucket>/results/stats_{year}.json`).
  - Use IAM roles with least privilege for reading/writing buckets.
  - Logging: CloudWatch (for Lambda) or container logs aggregated to a central store.
  - Monitoring & retries: Step Functions or Lambda destinations for failures and retries, with alerting via SNS.
- Considerations:
  - Data schema validation — consider using json schema, and fail fast when source CSV formats change.
  - Idempotency — ensure multiple triggers for same file don't duplicate processing; use object version or write with overwrite semantics.

  