"""
Strands Agent for specctl - Container orchestration transformation agent.

This package provides an AI agent built with Strands SDK that transforms
container orchestration specifications between Kubernetes, Amazon ECS, and
Docker Compose formats.
"""

import logging
import os
import sys

__version__ = "0.1.0"


def setup_logging():
    """
    Configure logging for the specctl_agent package.
    
    Sets up logging with:
    - Configurable log level via LOG_LEVEL environment variable
    - Formatted messages with timestamps, levels, and module names
    - Output to stdout for visibility
    
    Environment Variables:
        LOG_LEVEL: Set logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
                   Defaults to INFO if not set
    """
    # Get log level from environment variable, default to INFO
    log_level_name = os.environ.get('LOG_LEVEL', 'INFO').upper()
    
    # Map string to logging level
    log_level_map = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }
    
    # Get the logging level, default to INFO if invalid
    log_level = log_level_map.get(log_level_name, logging.INFO)
    
    # Create formatter with timestamp, level, module name, and message
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove existing handlers to avoid duplicates
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    
    # Add handler to root logger
    root_logger.addHandler(console_handler)
    
    # Set level for specctl_agent package logger
    package_logger = logging.getLogger('specctl_agent')
    package_logger.setLevel(log_level)
    
    # Log initialization message at DEBUG level
    package_logger.debug(f"Logging initialized at {log_level_name} level")


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module.
    
    Args:
        name: Name of the module (typically __name__)
        
    Returns:
        Logger instance configured with package settings
    """
    return logging.getLogger(name)


# Initialize logging when package is imported
setup_logging()

# Import main classes for easy access
from specctl_agent.agent import SpecctlAgent

__all__ = ['SpecctlAgent', 'setup_logging', 'get_logger']
