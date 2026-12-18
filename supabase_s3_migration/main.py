import uuid

from datetime import datetime, timezone
from pathlib import PurePosixPath

from dotenv import load_dotenv

load_dotenv()

from common.aws_client import create_s3_client
from common.config import DEST_BUCKET
from common.logger import (
    setup_logger,
    upload_log_to_s3,
    close_logger,
)

from .config import SOURCE_SCHEMA, TABLES
from .database import get_database_engine
from .extract import extract_table
from .transform import dataframe_to_parquet
from .load import upload_to_s3, upload_manifest_to_s3
from .validate import validate_table


PROCESS_NAME = "supabase-s3-migration"


def run_migration():
    logger, log_file, timestamp = setup_logger(PROCESS_NAME)

    s3 = None
    engine = None

    run_id = str(uuid.uuid4())

    migration_date = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d")

    manifest = {
        "run_id": run_id,
        "migration_date": migration_date,
        "source": "Supabase PostgreSQL",
        "destination": DEST_BUCKET,
        "tables": [],
    }

    try:
        logger.info("Starting Supabase migration: %s", run_id)
        logger.info("Destination bucket: %s", DEST_BUCKET)
        logger.info("Source schema: %s", SOURCE_SCHEMA)
        logger.info("Tables: %s", TABLES)

        s3 = create_s3_client()
        engine = get_database_engine()

        # One consistent database snapshot for the entire migration.
        with engine.connect() as connection:
            with connection.begin():

                for table_name in TABLES:
                    logger.info("Extracting table: %s", table_name)

                    dataframe, source_count = extract_table(
                        connection,
                        SOURCE_SCHEMA,
                        table_name,
                    )

                    logger.info(
                        "Extracted %s rows from %s",
                        source_count,
                        table_name,
                    )

                    # Transform to Parquet.
                    parquet_data = dataframe_to_parquet(dataframe)

                    # Build the destination S3 key.
                    s3_key = str(
                        PurePosixPath(
                            "raw",
                            "supabase",
                            f"migration_date={migration_date}",
                            f"run_id={run_id}",
                            table_name,
                            "data.parquet",
                        )
                    )

                    # Upload Parquet data.
                    upload_info = upload_to_s3(
                        s3,
                        parquet_data,
                        s3_key,
                    )

                    # Validate extracted row count against source count.
                    validation = validate_table(
                        table_name,
                        source_count,
                        len(dataframe),
                    )

                    logger.info(
                        "Validation result for %s: %s",
                        table_name,
                        validation["status"],
                    )

                    if validation["status"] != "SUCCESS":
                        raise RuntimeError(
                            f"Validation failed for {table_name}"
                        )

                    manifest["tables"].append({
                        "table": table_name,
                        "row_count": source_count,
                        "s3_key": s3_key,
                        "file_size": upload_info["file_size"],
                        "sha256": upload_info["sha256"],
                        "status": "SUCCESS",
                    })

        # Publish the manifest only after every table succeeds.
        manifest["status"] = "SUCCESS"

        manifest_key = str(
            PurePosixPath(
                "metadata",
                f"migration_date={migration_date}",
                run_id,
                "migration_manifest.json",
            )
        )

        upload_manifest_to_s3(
            s3,
            manifest,
            manifest_key,
        )

        logger.info(
            "Migration manifest uploaded: s3://%s/%s",
            DEST_BUCKET,
            manifest_key,
        )

        logger.info(
            "Supabase migration completed successfully: %s",
            run_id,
        )

    except Exception:
        manifest["status"] = "FAILED"
        logger.exception(
            "Supabase migration failed: %s",
            run_id,
        )
        raise

    finally:
        if engine is not None:
            engine.dispose()

        # Close only this process's logger handlers.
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
            print(
                "AWS client unavailable. "
                f"Local log retained at: {log_file}"
            )


if __name__ == "__main__":
    run_migration()
