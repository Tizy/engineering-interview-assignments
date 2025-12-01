import json

def write_json(records, path):
    """
    Writes records to a JSON file with UTF-8 encoding and pretty formatting.
    
    Parameters:
    - records: List of dictionaries or JSON-serializable data to write
    - path: Output file path for the JSON file
    
    Raises:
    - RuntimeError: If file cannot be written due to permissions or OS errors
    """
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=4, ensure_ascii=False)
    except PermissionError:
        raise RuntimeError(f"Cannot write to {path}: permission denied")
    except OSError as e:
        raise RuntimeError(f"OS error while writing {path}: {e}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error writing {path}: {e}")