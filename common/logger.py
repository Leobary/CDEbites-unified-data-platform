import logging
import os
import tempfile

from datetime import datetime, timezone

from common.config import DEST_BUCKET, LOG_PREFIX


def setup_logger(process_name):
    """
    Create a dedicated logger and local log file.
    """

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    log_file = tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".log",
        prefix=f"{process_name}_",
        delete=False,
    )

    log_file.close()

    logger = logging.getLogger(process_name)

    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Remove existing handlers for this logger.
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    file_handler = logging.FileHandler(log_file.name)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger, log_file.name, timestamp


def upload_log_to_s3(s3, log_file, timestamp, process_name):
    """
    Upload the local log file to the destination S3 bucket.

    The local file is deleted only after a successful upload.
    """

    log_key = (
        f"{LOG_PREFIX}{process_name}/"
        f"{process_name}_{timestamp}.log"
    )

    try:
        s3.upload_file(
            log_file,
            DEST_BUCKET,
            log_key,
        )

        os.remove(log_file)

        print(
            f"Log uploaded: s3://{DEST_BUCKET}/{log_key}"
        )

    except Exception:
        print(
            "Log upload failed. Local log retained at: "
            f"{log_file}"
        )
        raise


def close_logger(logger):
    """
    Flush and close handlers belonging to this logger only.
    """

    for handler in logger.handlers[:]:
        handler.flush()
        handler.close()
        logger.removeHandler(handler)
