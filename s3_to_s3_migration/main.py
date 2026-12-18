import argparse
import time

from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

from common.aws_client import create_s3_client

from common.config import DEST_BUCKET

from .config import (
    SOURCE_BUCKET,
    SOURCE_PREFIXES,
)

from common.logger import (
    setup_logger,
    upload_log_to_s3,
    close_logger,
)

from .config import SOURCE_PREFIXES
from .s3_operations import migrate_prefix


PROCESS_NAME = "s3-to-s3-migration"


def main():

    parser = argparse.ArgumentParser(
        description="Events and Telemetry S3 Parquet Migration"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview migration without copying files",
    )

    args = parser.parse_args()

    logger, log_file, timestamp = setup_logger(PROCESS_NAME)

    s3 = None
    start_time = time.time()

    try:
        logger.info("=" * 60)
        logger.info("STARTING TELEMETRY S3 MIGRATION")
        logger.info("Source bucket: %s", SOURCE_BUCKET)
        logger.info("Destination bucket: %s", DEST_BUCKET)
        logger.info("Dry run: %s", args.dry_run)

        s3 = create_s3_client()

        overall_results = {}

        for prefix in SOURCE_PREFIXES:

            logger.info("Starting migration: %s", prefix)

            results = migrate_prefix(
                s3,
                prefix,
                logger,
                args.dry_run,
            )

            overall_results[prefix] = results

            logger.info(
                "Completed %s: %s",
                prefix,
                results,
            )

        # Calculate final summary.
        total_success = sum(
            result["SUCCESS"]
            for result in overall_results.values()
        )

        total_skipped = sum(
            result["SKIPPED"]
            for result in overall_results.values()
        )

        total_failed = sum(
            result["FAILED"]
            for result in overall_results.values()
        )

        total_dry_run = sum(
            result["DRY_RUN"]
            for result in overall_results.values()
        )

        duration = round(time.time() - start_time, 2)

        logger.info("=" * 60)
        logger.info("MIGRATION SUMMARY")
        logger.info("Successful: %d", total_success)
        logger.info("Skipped: %d", total_skipped)
        logger.info("Failed: %d", total_failed)
        logger.info("Dry run: %d", total_dry_run)
        logger.info("Duration: %s seconds", duration)

        if total_failed > 0:
            raise RuntimeError(
                f"Migration failed for {total_failed} objects"
            )

        logger.info("MIGRATION COMPLETED SUCCESSFULLY")

    except Exception:
        logger.exception("MIGRATION FAILED")
        raise

    finally:
        logger.info(
            "Migration ended at: %s",
            datetime.now(timezone.utc).isoformat(),
        )

        # Close only this process's logging handlers.
        close_logger(logger)

        if s3 is not None:
            try:
                upload_log_to_s3(
                    s3,
                    log_file,
                    timestamp,
                    PROCESS_NAME,
                )
            except Exception:
                # Do not mask the original migration exception.
                print(
                    "Log upload failed. "
                    f"Local log retained at: {log_file}"
                )
        else:
            print(
                "AWS client unavailable. "
                f"Local log retained at: {log_file}"
            )


if __name__ == "__main__":
    main()
