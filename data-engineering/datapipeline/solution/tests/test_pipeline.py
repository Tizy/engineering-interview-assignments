"""
Test suite for F1 statistics pipeline.

This module contains comprehensive unit and integration tests for the F1 race
statistics pipeline, covering data I/O, utility functions, data transformation,
and end-to-end pipeline execution.

Test Categories:
- Data I/O: CSV reading/writing and error handling
- Utilities: Datetime formatting and directory creation
- Transform: Race statistics generation with various edge cases
- Integration: Full pipeline execution from CSV input to JSON output
"""

import json
import pandas as pd
import pytest

from pipeline.etl.extract import read_csv
from pipeline.etl.load import write_json
from pipeline.utils import build_race_datetimes, ensure_results_dir
from pipeline.etl.transform import build_yearly_stats
from src.main import main

# -----------------------------
# Fixtures
# -----------------------------
@pytest.fixture
def tmp_dir(tmp_path):
    """Provides a temporary directory for test file operations."""
    return tmp_path

@pytest.fixture
def sample_races_df():
    """
    Creates a sample races DataFrame with two races.
    Includes one race with time specified and one without (None).
    """
    return pd.DataFrame({
        "raceId": [1, 2, 3],
        "year": [2024, 2024, 2024],
        "round": [1, 2, 3],
        "name": ["Grand Prix A", "Grand Prix B", "Grand Prix C"],
        "date": ["2024-07-07", "2024-07-14", "2024-07-21"],
        "time": ["14:00", None, "9:5"]
    })

@pytest.fixture
def sample_results_df():
    """
    Creates a sample results DataFrame with two race winners.
    Includes one result with fastest lap time and one without (None).
    """
    return pd.DataFrame({
        "raceId": [1, 2, 3],
        "driverId": [101, 102, 103],
        "position": [1, 1, 1],
        "fastestLapTime": ["1:30.000", None, "1:29.4"]
    })

# -----------------------------
# Tests for data_io
# -----------------------------
def test_read_csv_success(tmp_dir):
    """Tests successful CSV reading with dtype mapping."""
    # Create a temporary CSV file with sample data
    path = tmp_dir / "races.csv"
    pd.DataFrame({"raceId": [1], "year": [2024], "round": [1]}).to_csv(path, index=False)
    
    # Read the CSV with specified dtypes
    df = read_csv(path, dtype_map={"raceId": "int64", "year": "int64", "round": "int64"}, file_label="races.csv")
    
    # Verify DataFrame is not empty
    assert not df.empty
    # Verify dtype was correctly applied
    assert df.dtypes["raceId"] == "int64"

def test_read_csv_missing_file(tmp_dir):
    """Tests that reading a non-existent CSV raises RuntimeError."""
    # Specify path to a file that doesn't exist
    path = tmp_dir / "missing.csv"
    
    # Verify RuntimeError is raised when file is missing
    with pytest.raises(RuntimeError):
        read_csv(path, dtype_map={"raceId": "int64"}, file_label="missing.csv")

def test_write_json_success(tmp_dir):
    """Tests successful JSON file writing."""
    # Prepare output path and sample records
    path = tmp_dir / "out.json"
    records = [{"a": 1}, {"b": 2}]
    
    # Write records to JSON file
    write_json(records, path)
    
    # Read back the JSON and verify content
    data = json.loads(path.read_text(encoding="utf-8"))
    # Verify first record was written correctly
    assert data[0]["a"] == 1

# -----------------------------
# Tests for utils
# -----------------------------
def test_time_to_seconds():
    """Tests conversion of time string to seconds."""
    from pipeline.utils import time_to_seconds
    
    # Normal case: 1 minute 30 seconds
    assert time_to_seconds("1:30.000") == 90.0
    
    # With decimal seconds
    assert time_to_seconds("1:29.4") == 89.4
    
    # Zero minutes
    assert time_to_seconds("0:45.5") == 45.5
    
    # Multiple digit minutes
    assert time_to_seconds("12:34.567") == 754.567
    
    # None/empty string handling
    assert time_to_seconds(None) is None
    assert time_to_seconds("") is None

def test_seconds_to_time_str():
    """Tests conversion of seconds back to time string format."""
    from pipeline.utils import seconds_to_time_str
    
    # Normal case: 90 seconds = 01:30.0
    assert seconds_to_time_str(90.0) == "01:30.0"
    
    # With decimal
    assert seconds_to_time_str(89.4) == "01:29.4"
    
    # Zero minutes
    assert seconds_to_time_str(45.5) == "00:45.5"
    
    # Multiple digit minutes
    assert seconds_to_time_str(754.567) == "12:34.6"  # rounded to 1 decimal
    
    # None handling
    assert seconds_to_time_str(None) is None

def test_build_race_datetimes(sample_races_df):
    """Tests datetime string generation from race date and time columns."""
    # Build datetime strings from sample races
    datetimes = build_race_datetimes(sample_races_df)
    print(datetimes)
    
    # Verify first race with explicit time (14:00)
    assert datetimes.iloc[0].startswith("2024-07-07T14:00:00")
    # Verify second race defaults to midnight when time is None
    assert datetimes.iloc[1].startswith("2024-07-14T00:00:00")
    # Verify third race with single-digit hour and minute
    assert datetimes.iloc[2].startswith("2024-07-21T09:05:00")

def test_ensure_results_dir(tmp_dir):
    """Tests that results directory is created if it doesn't exist."""
    # Specify a results directory path that doesn't exist yet
    path = tmp_dir / "results"
    
    # Ensure the directory is created
    ensure_results_dir(path)
    
    # Verify the path exists
    assert path.exists()
    # Verify it's a directory
    assert path.is_dir()

# -----------------------------
# Tests for transform
# -----------------------------
def test_single_race_normal_case():
    races = pd.DataFrame([{
        "raceId": 1, "year": 2024, "round": 12,
        "name": "British GP", "date": "2024-07-07", "time": "14:00:00"
    }])
    results = pd.DataFrame([
        {"raceId": 1, "driverId": 1, "position": 1, "fastestLapTime": "01:29.4"},
        {"raceId": 1, "driverId": 2, "position": 2, "fastestLapTime": "01:30.2"},
    ])

    stats = build_yearly_stats(races, results)
    race = stats[2024][0]
    print(race)
    assert race["Race Name"] == "British GP"
    assert race["Race Round"] == 12
    assert race["Race Winning driverId"] == 1
    assert race["Race Fastest Lap"] == "01:29.4"
    assert race["Race Datetime"].startswith("2024-07-07T14:00:00")

def test_missing_fastest_lap():
    races = pd.DataFrame([{
        "raceId": 10, "year": 2024, "round": 5,
        "name": "Monaco GP", "date": "2024-05-26", "time": None
    }])
    results = pd.DataFrame([{
        "raceId": 10, "driverId": 7, "position": 1, "fastestLapTime": None
    }])

    stats = build_yearly_stats(races, results)
    race = stats[2024][0]
    assert race["Race Winning driverId"] == 7
    assert race["Race Fastest Lap"] == "N/A"
    assert race["Race Datetime"].endswith("T00:00:00.000")

def test_fastest_lap_different_driver():
    races = pd.DataFrame([{
        "raceId": 20, "year": 2024, "round": 8,
        "name": "Canada GP", "date": "2024-06-09", "time": "14:00:00"
    }])
    results = pd.DataFrame([
        {"raceId": 20, "driverId": 11, "position": 1, "fastestLapTime": "01:29.9"},
        {"raceId": 20, "driverId": 12, "position": 2, "fastestLapTime": "01:28.0"},
    ])

    stats = build_yearly_stats(races, results)
    race = stats[2024][0]
    # Winner is driver 11
    assert race["Race Winning driverId"] == 11
    # Fastest lap is from driver 12
    assert race["Race Fastest Lap"] == "01:28.0"

def test_tie_fastest_lap_times():
    races = pd.DataFrame([{
        "raceId": 30, "year": 2024, "round": 9,
        "name": "Spanish GP", "date": "2024-06-02", "time": "15:00:00"
    }])
    results = pd.DataFrame([
        {"raceId": 30, "driverId": 21, "position": 1, "fastestLapTime": "01:27.5"},
        {"raceId": 30, "driverId": 22, "position": 2, "fastestLapTime": "01:27.5"},
        {"raceId": 30, "driverId": 23, "position": 3, "fastestLapTime": "01:28.0"},
    ])

    stats = build_yearly_stats(races, results)
    race = stats[2024][0]

    # Winner is driver 21
    assert race["Race Winning driverId"] == 21
    # Fastest lap is the tied time (01:27.5)
    assert race["Race Fastest Lap"] == "01:27.5"
    # Datetime formatting still correct
    assert race["Race Datetime"].startswith("2024-06-02T15:00:00")    

def test_multiple_years():
    races = pd.DataFrame([
        {"raceId": 1, "year": 2024, "round": 12, "name": "British GP", "date": "2024-07-07", "time": "14:00:00"},
        {"raceId": 2, "year": 2025, "round": 1, "name": "Australian GP", "date": "2025-03-15", "time": "16:00:00"},
    ])
    results = pd.DataFrame([
        {"raceId": 1, "driverId": 1, "position": 1, "fastestLapTime": "01:29.4"},
        {"raceId": 2, "driverId": 3, "position": 1, "fastestLapTime": "01:25.0"},
    ])

    stats = build_yearly_stats(races, results)
    assert 2024 in stats and 2025 in stats
    assert stats[2024][0]["Race Winning driverId"] == 1
    assert stats[2025][0]["Race Winning driverId"] == 3

def test_race_with_no_winner():
    races = pd.DataFrame([{
        "raceId": 40, "year": 2024, "round": 10,
        "name": "German GP", "date": "2024-07-21", "time": "14:00:00"
    }])
    # Results have drivers but none with position == 1
    results = pd.DataFrame([
        {"raceId": 40, "driverId": 31, "position": 2, "fastestLapTime": "01:27.8"},
        {"raceId": 40, "driverId": 32, "position": 3, "fastestLapTime": "01:28.1"},
    ])

    stats = build_yearly_stats(races, results)
    race = stats[2024][0]

    # Winner should be missing (nullable Int64 → NaN, becomes None in dict)
    assert race["Race Winning driverId"] is None
    # Fastest lap still computed correctly
    assert race["Race Fastest Lap"] == "01:27.8"
    # Datetime formatting correct
    assert race["Race Datetime"].startswith("2024-07-21T14:00:00")    

def test_empty_input():
    races = pd.DataFrame(columns=["raceId","year","round","name","date","time"])
    results = pd.DataFrame(columns=["raceId","driverId","position","fastestLapTime"])
    stats = build_yearly_stats(races, results)
    assert stats == {}

# -----------------------------
# End-to-end pipeline test
# -----------------------------

def test_main_end_to_end(tmp_path, monkeypatch):
    """
    Full integration test that runs the entire pipeline from CSV input to JSON output.
    Uses monkeypatch to simulate command-line arguments.
    """
    # Prepare temporary input CSV files
    races_csv = tmp_path / "races.csv"
    results_csv = tmp_path / "results.csv"
    results_dir = tmp_path / "results"

    # Create races.csv with a single race
    pd.DataFrame([{
        "raceId": 1, "year": 2024, "round": 12,
        "name": "British GP", "date": "2024-07-07", "time": "14:00:00"
    }]).to_csv(races_csv, index=False)

    # Create results.csv with a winner and fastest lap
    pd.DataFrame([{
        "raceId": 1, "driverId": 1, "position": 1, "fastestLapTime": "01:29.4"
    }]).to_csv(results_csv, index=False)

    # Monkeypatch sys.argv to simulate command-line arguments
    monkeypatch.setattr("sys.argv", [
        "main.py",
        "--source-data", str(tmp_path),
        "--results", str(results_dir)
    ])

    # Execute the main pipeline function
    main()

    # Verify the output JSON file was created
    out_file = results_dir / "stats_2024.json"
    assert out_file.exists()

    # Load and verify the JSON contents
    data = json.loads(out_file.read_text())
    # Verify race name is correct
    assert data[0]["Race Name"] == "British GP"
    # Verify winning driver ID
    assert data[0]["Race Winning driverId"] == 1
    # Verify fastest lap time format
    assert data[0]["Race Fastest Lap"].startswith("01:29")

# -----------------------------
# End of tests    