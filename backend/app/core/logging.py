"""
Structured logging configuration for SASRS.

Every major processing stage produces logs with subsystem identification.
Errors clearly identify which subsystem failed.
"""

import logging
import sys
from typing import Optional


# Subsystem loggers — each component gets its own named logger
SUBSYSTEMS = [
    "sasrs",
    "sasrs.api",
    "sasrs.vision",
    "sasrs.vision.detection",
    "sasrs.vision.tracking",
    "sasrs.vision.court",
    "sasrs.vision.trajectory",
    "sasrs.vision.events",
    "sasrs.rules",
    "sasrs.rules.tennis",
    "sasrs.pipeline",
    "sasrs.storage",
]


class SubsystemFormatter(logging.Formatter):
    """Custom formatter that pads subsystem names for aligned output."""

    def format(self, record: logging.LogRecord) -> str:
        # Shorten the logger name for display
        name = record.name
        if name.startswith("sasrs."):
            name = name[6:]  # Remove "sasrs." prefix for brevity
        record.subsystem = name
        return super().format(record)


def setup_logging(
    level: str = "INFO",
    log_format: Optional[str] = None,
) -> None:
    """
    Configure structured logging for the entire application.

    Args:
        level: Log level string (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Optional custom format string
    """
    if log_format is None:
        log_format = "%(asctime)s [%(levelname)-8s] %(name)-30s │ %(message)s"

    formatter = SubsystemFormatter(log_format, datefmt="%Y-%m-%d %H:%M:%S")

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    # Configure root sasrs logger
    root_logger = logging.getLogger("sasrs")
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    root_logger.addHandler(console_handler)
    root_logger.propagate = False

    # Suppress noisy third-party loggers
    logging.getLogger("ultralytics").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(subsystem: str) -> logging.Logger:
    """
    Get a named logger for a specific subsystem.

    Args:
        subsystem: Dotted subsystem name, e.g. "sasrs.vision.detection"

    Returns:
        Configured logger instance

    Example:
        logger = get_logger("sasrs.vision.court")
        logger.info("Court calibration completed")
        logger.info("Calibration confidence: %.2f", 0.96)
        logger.error("Court calibrator lost %d keypoints", 3)
    """
    if not subsystem.startswith("sasrs"):
        subsystem = f"sasrs.{subsystem}"
    return logging.getLogger(subsystem)
