import logging

def setup_logger():
    """
    Configures logging for the pipeline.
    Call this once at the start of your program.
    """
    logging.basicConfig(
        level=logging.INFO,  # INFO, WARNING, ERROR, DEBUG
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler()]  # log to console
    )
    return logging.getLogger(__name__)