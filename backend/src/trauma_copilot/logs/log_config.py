import logging
import sys

# Central configuration variables
LOG_LEVEL = logging.INFO
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 1. Get the root logger and set its global level
root_logger = logging.getLogger()
root_logger.setLevel(LOG_LEVEL)

# 2. Configure handlers immediately if they don't exist yet
if not root_logger.hasHandlers():
    _formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    # Stream directly to sys.stdout for Docker collection
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(_formatter)
    root_logger.addHandler(console_handler)

def get_logger(module_name: str) -> logging.Logger:
    """
    Returns a named child logger for the calling module.
    The logging system is automatically configured on first import.
    """
    return logging.getLogger(module_name)
