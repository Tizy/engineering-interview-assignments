# Centralized dtype maps and any shared constants
# Data type mappings for reading CSV files
RACES_DTYPE_MAP = {
    "raceId": "Int64",
    "year": "Int64",
    "round": "Int64",
}
# Data type mappings for reading CSV files
RESULTS_DTYPE_MAP = {
    "raceId": "Int64",
    "driverId": "Int64",
    "position": "Int64",
}

# Default output columns for the JSON records
# These columns define the standard structure for race statistics output
DEFAULT_OUTPUT_COLS = [
    "Race Name",           # Name of the race event
    "Race Round",          # Championship round number
    "Race Datetime",       # ISO-8601 formatted race datetime
    "Race Winning driverId",  # ID of the race winner
    "Race Fastest Lap",    # Fastest lap time in MM:SS.s format
    "year",                # Year for grouping (internal, not in final output)
]