import pandas as pd

def read_csv(path, dtype_map=None, file_label="CSV file"):
    """
    Generic CSV reader with dtype mapping and error handling.

    Parameters
    ----------
    path : str or Path
        Path to the CSV file
    dtype_map : dict, optional
        Dictionary of column names to dtypes
    file_label : str, optional
        Friendly name for error messages (e.g. 'races.csv')

    Returns
    -------
    pd.DataFrame
        DataFrame with specified dtypes applied

    Raises
    ------
    RuntimeError
        If file is missing, corrupted, or cannot be parsed
    """
    try:
        return pd.read_csv(path, dtype=dtype_map, encoding="utf-8")
    except FileNotFoundError:
        raise RuntimeError(f"Missing {file_label} at {path}")
    except pd.errors.ParserError as e:
        raise RuntimeError(f"Error parsing {file_label}: {e}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error reading {file_label}: {e}")