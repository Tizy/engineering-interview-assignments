"""
Transform module for F1 race statistics pipeline.

This module contains functions for transforming raw race and results data into
structured yearly statistics suitable for JSON output.
"""

import pandas as pd
from pipeline.utils import time_to_seconds, seconds_to_time_str, build_race_datetimes
from pipeline.config.schema import DEFAULT_OUTPUT_COLS

def build_yearly_stats(races: pd.DataFrame, results: pd.DataFrame):
    """
    Builds yearly race statistics by merging race and results data.
    
    This function processes F1 race data to create structured statistics for each race,
    focusing on race winners and fastest lap times. It performs the following operations:
    1. Filters results to identify race winners (position 1)
    2. Calculates the minimum (fastest) lap time for each race
    3. Merges race metadata with winner and fastest lap information
    4. Formats the data into JSON-compatible records
    5. Groups records by year
    
    Parameters
    ----------
    races : pd.DataFrame
        DataFrame containing race metadata with columns:
        - raceId: Unique identifier for each race
        - name: Name of the race (e.g., "British Grand Prix")
        - round: Round number in the championship
        - date: Race date in YYYY-MM-DD format
        - time: Race time (can be None, defaults to 00:00:00)
        - year: Year of the race
        
    results : pd.DataFrame
        DataFrame containing race results with columns:
        - raceId: Foreign key linking to races
        - driverId: Unique identifier for the driver
        - position: Finishing position (1 = winner)
        - fastestLapTime: Fastest lap time in MM:SS.sss format (can be None)
    
    output_cols : list, optional
        List of column names to include in the output records.
        Defaults to DEFAULT_OUTPUT_COLS.
    
    Returns
    -------
    dict
        Dictionary keyed by year (int), where each value is a list of race records.
        Each race record contains:
        - Race Name: Name of the race
        - Race Round: Round number (integer)
        - Race Datetime: ISO-8601 formatted datetime string
        - Race Winning driverId: ID of the winning driver (integer or None)
        - Race Fastest Lap: Fastest lap time formatted as MM:SS.s, or "N/A" if missing
        
    Notes
    -----
    - If no fastest lap times are available for a race, the field is set to "N/A"
    - Drivers with missing driverId are excluded from winner consideration
    - Empty input DataFrames will return an empty dictionary
    """
    # Drops rows with missing driverId and filters for position 1 to identify winners
    driver_results = results.dropna(subset=["driverId"])
    winners = driver_results.loc[driver_results["position"] == 1, ["raceId", "driverId"]] \
               .rename(columns={"driverId": "Race Winning driverId"})
   
    # Calculate fastest lap time per race by finding the minimum lap time
    fastest_results = results.dropna(subset=["fastestLapTime"]).copy()
    fastest_results["fastestLapTime"] = fastest_results["fastestLapTime"].apply(time_to_seconds)
    fastest = (
        fastest_results.groupby("raceId", as_index=False)["fastestLapTime"]
        .min()
        .rename(columns={"fastestLapTime": "Race Fastest Lap"})
    )
    # Convert fastest lap times back to MM:SS.s format
    fastest["Race Fastest Lap"] = fastest["Race Fastest Lap"].apply(seconds_to_time_str)  
   
    # Merge race metadata with winners and fastest lap information
    # Using left joins to preserve all races, with winners/fastest laps as optional
    merged = races \
        .merge(winners, on="raceId", how="left") \
        .merge(fastest, on="raceId", how="left") \

    # Build standardized output fields for JSON records
    # Map original column names to required output field names
    merged["Race Name"] = merged["name"]
    merged["Race Round"] = merged["round"].astype("Int64")  # Use Int64 for nullable integers
    merged["Race Winning driverId"] = merged["Race Winning driverId"].astype("Int64")
    
    # Handle missing fastest lap times by setting them to "N/A"
    merged["Race Fastest Lap"] = merged["Race Fastest Lap"].fillna("N/A")
    
    # Build ISO-8601 formatted datetime strings from date and time columns
    merged["Race Datetime"] = build_race_datetimes(merged, date_col="date", time_col="time")

    dataset = merged[DEFAULT_OUTPUT_COLS].copy()

    # Group records by year and convert to dictionary format
    # Each year maps to a list of race records (as dictionaries)
    stats_by_year = {}
    for year, group in dataset.groupby("year"):
        # Convert each group to a list of dictionaries, excluding the year column
        records = group.drop(columns=["year"]).to_dict(orient="records")
        stats_by_year[int(year)] = records

    return stats_by_year
