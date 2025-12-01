import argparse
from pathlib import Path
import os
from pipeline.logger.logging import setup_logger
from pipeline.etl.extract import read_csv
from pipeline.utils.utils import ensure_results_dir
from pipeline.etl.transform import build_yearly_stats
from pipeline.etl.load import write_json
from pipeline.config.schema import RACES_DTYPE_MAP, RESULTS_DTYPE_MAP

# Initialize logger 
logging = setup_logger()

def parse_args():
    """
    Parses command-line arguments for the F1 stats pipeline.
    
    Returns:
    - argparse.Namespace: Parsed arguments with source_data and results paths
    """
    parser = argparse.ArgumentParser(description="F1 stats pipeline")
    parser.add_argument("--source-data", "-s", default="source-data", help="Path to source-data folder containing races.csv and results.csv")
    parser.add_argument("--results", "-r", default="results", help="Path to output results folder")
    return parser.parse_args()

def main():
    """Main entry point of the application."""
    args = parse_args()
    source_dir = Path(args.source_data)
    results_dir = Path(args.results)

    races_csv = os.path.join(source_dir, "races.csv")
    results_csv = os.path.join(source_dir, "results.csv")

    # Read source data
    try:
        races = read_csv(
            races_csv,
            dtype_map=RACES_DTYPE_MAP,
            file_label="races.csv"
        )
        results = read_csv(
            results_csv,
            dtype_map=RESULTS_DTYPE_MAP,
            file_label="results.csv"
        )
        logging.info("Successfully read input CSV files")
    except RuntimeError as e:
        logging.error(f"Pipeline failed while reading: {e}")
        return
    
    # Ensure results folder exists
    ensure_results_dir(results_dir)

    # Build stats grouped by year
    stats_by_year = build_yearly_stats(races, results)

    # Write one JSON file per year
    for year, records in stats_by_year.items():
        out_path = results_dir / f"stats_{year}.json"
        try:
            write_json(records, out_path)
            logging.info(f"Wrote {out_path} with {len(records)} races")
        except RuntimeError as e:
            logging.error(f"Pipeline failed while writing {out_path}: {e}")
            # continue loop to attempt writing other years
    

if __name__ == "__main__":
    main()