import logging
import os
from typing import Optional

# Get logger configuration from environment
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_FORMAT = os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger for the given module name.
    
    Usage:
        logger = get_logger(__name__)
        logger.debug("Debug message")
        logger.info("Info message")
        logger.error("Error message")
    """
    logger = logging.getLogger(name)
    
    # Only configure if not already configured
    if not logger.handlers:
        level = getattr(logging, LOG_LEVEL, logging.INFO)
        logger.setLevel(level)
        
        handler = logging.StreamHandler()
        handler.setLevel(level)
        
        formatter = logging.Formatter(LOG_FORMAT)
        handler.setFormatter(formatter)
        
        logger.addHandler(handler)
    
    return logger


def set_log_level(level: str) -> None:
    """
    Set the log level for all locket_unofficial loggers.
    
    Args:
        level: Log level as string ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    for logger_name in ['locket_unofficial.auth', 'locket_unofficial.client', 'locket_unofficial.http']:
        logger = logging.getLogger(logger_name)
        logger.setLevel(log_level)
        for handler in logger.handlers:
            handler.setLevel(log_level)
