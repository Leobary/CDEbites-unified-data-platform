from dotenv import load_dotenv

load_dotenv()

from common.aws_client import create_s3_client
from common.config import DEST_BUCKET
from common.logger import (
    setup_logger,
    upload_log_to_s3,
    close_logger,
)

from .google_client import create_google_services
from .drive_operations import list_google_sheets
from .sheets_operations import export_first_tab_as_csv
from .s3_operations import upload_to_s3


PROCESS_NAME = "google-sheets-to-s3"


def main():
    logger, log_file, timestamp = setup_logger(PROCESS_NAME)

    s3 = None
    failures = 0

    try:
        logger.info("Google Sheets ingestion started")
        logger.info("Destination bucket: %s", DEST_BUCKET)

        drive, sheets = create_google_services()
        s3 = create_s3_client()

        files = list_google_sheets(drive)

        logger.info("Found %s Google Sheets files", len(files))

        if len(files) != 4:
            logger.warning(
                "Expected 4 spreadsheets but found %s",
                len(files),
            )

        for file in files:
            file_name = file.get("name", "unknown")

            try:
                file_id = file["id"]

                logger.info("Processing %s", file_name)

                csv_data, tab_name = export_first_tab_as_csv(
                    sheets,
                    file_id,
                )

                s3_key = upload_to_s3(
                    s3,
                    file_name,
                    file_id,
                    csv_data,
                )

                logger.info(
                    "SUCCESS | %s | Tab: %s | S3 key: %s",
                    file_name,
                    tab_name,
                    s3_key,
                )

            except Exception:
                failures += 1
                logger.exception("FAILED | %s", file_name)

        logger.info(
            "Ingestion completed | Total: %s | Failed: %s",
            len(files),
            failures,
        )

        if failures:
            raise RuntimeError(
                f"Ingestion completed with {failures} failed file(s)"
            )

        logger.info("Google Sheets ingestion completed successfully")

    except Exception:
        logger.exception("Google Sheets ingestion failed")
        raise

    finally:
        # Close this process's handlers before uploading its log.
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
                print(
                    "Log upload failed. Local log retained at: "
                    f"{log_file}"
                )
        else:
            print(f"Local log retained at: {log_file}")


if __name__ == "__main__":
    main()
