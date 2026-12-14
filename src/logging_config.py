import json
import logging

from datetime import datetime, timezone
from pathlib import Path

from src.config import LOG_DIR


class JSONFormatter(logging.Formatter):
    """Format log events as structured JSON."""

    def format(self, record):
        event = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if record.exc_info:
            event["exception"] = self.formatException(
                record.exc_info
            )

        return json.dumps(event)


def configure_logging(run_id, log_dir=LOG_DIR):
    """Configure console and structured file logging."""

    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    log_path = log_dir / f"pipeline_{run_id}.jsonl"

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        handler.close()

    file_handler = logging.FileHandler(
        log_path,
        encoding="utf-8",
    )
    file_handler.setFormatter(JSONFormatter())

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(
        logging.Formatter(
            "%(levelname)s | %(message)s"
        )
    )

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    return log_path
