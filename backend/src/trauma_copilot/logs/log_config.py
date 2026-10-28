import logging
import sys

# Logging done in docker. Access using: docker logs -f  trauma-guidelines-co-pilot-backend-1 > log1.log

LOG_LEVEL = logging.INFO
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

root_logger = logging.getLogger()
root_logger.setLevel(LOG_LEVEL)

if not root_logger.hasHandlers():
    _formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(_formatter)
    root_logger.addHandler(console_handler)

def get_logger(module_name: str) -> logging.Logger:

    return logging.getLogger(module_name)
