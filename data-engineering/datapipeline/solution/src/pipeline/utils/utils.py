import pandas as pd

def time_to_seconds(s):
    """
    Convert a time string in mm:ss.S format to total seconds as float.
    Parameters
    ----------      
    s : str
        Time string in mm:ss.S format (e.g., "1:23.4")
        Returns
        -------
        float
        Total time in seconds (e.g., 83.4)
    """
    if pd.isna(s) or s == "":
        return None
    mins, secs = s.split(":")
    return int(mins) * 60 + float(secs)

def seconds_to_time_str(s):
    """
    Convert total seconds as float back to mm:ss.S format.
    Parameters
    ----------
    s : float
        Total time in seconds (e.g., 83.4)
    Returns
    -------
    str
        Time string in mm:ss.S format (e.g., "01:23.4")
    """
    if pd.isna(s):
        return None
    minutes = int(s // 60)
    seconds = s % 60
    # format with leading zero for minutes and 1 decimal place
    return f"{minutes:02d}:{seconds:04.1f}"

def build_race_datetimes(df: pd.DataFrame, date_col: str = "date", time_col: str = "time") -> pd.Series:
    """
    Vectorized function to build ISO-8601 race datetime strings from date and time columns.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame containing race date and time columns.
    date_col : str
        Column name for the race date (default: "date").
    time_col : str
        Column name for the race time (default: "time").

    Returns
    -------
    pd.Series
        Series of formatted datetime strings like "2024-07-07T14:00:00.000".
    """

    # Fill missing times with "00:00:00"
    times = df[time_col].fillna("00:00:00").astype(str)

    # Normalize time formats to HH:MM:SS
    normalized = pd.to_datetime(times, format="%H:%M", errors="coerce").fillna(
        pd.to_datetime(times, format="%H:%M:%S", errors="coerce")
    ).dt.strftime("%H:%M:%S")

    # Combine date + time into one string
    datetime_str = df[date_col].astype(str) + " " + normalized

    # Convert to pandas datetime (UTC)
    datetimes = pd.to_datetime(datetime_str, utc=True, errors="coerce")

    # Format as ISO-8601 string with milliseconds
    return datetimes.dt.strftime("%Y-%m-%dT%H:%M:%S.000")


def ensure_results_dir(path):
    """
    Ensures that directory exists; creates it if it does not.

    Parameters
    ----------
    path : pathlib.Path
        Path to the directory.
    """
    import os

    os.makedirs(path, exist_ok=True)