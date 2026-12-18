import math
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlencode

from botocore.exceptions import ClientError

from common.config import DEST_BUCKET, DEST_KMS_KEY

from .config import (
    SOURCE_BUCKET,
    MAX_WORKERS,
    MULTIPART_THRESHOLD,
    PART_SIZE,
)


def already_copied(s3, source_key):
    """
    Check whether the destination object appears to match the source.

    Uses object size and ETag as a preliminary comparison.
    """

    source = s3.head_object(
        Bucket=SOURCE_BUCKET,
        Key=source_key,
    )

    try:
        destination = s3.head_object(
            Bucket=DEST_BUCKET,
            Key=source_key,
        )

    except ClientError as error:
        code = error.response["Error"]["Code"]

        if code in ("404", "NoSuchKey", "NotFound"):
            return False

        raise

    return (
        source["ContentLength"] == destination["ContentLength"]
        and source["ETag"] == destination["ETag"]
    )


def get_encryption_settings():
    """Return destination encryption settings."""

    if not DEST_KMS_KEY:
        return {}

    return {
        "ServerSideEncryption": "aws:kms",
        "SSEKMSKeyId": DEST_KMS_KEY,
    }


def copy_small_file(s3, source_key):
    """Copy an object using the standard S3 copy operation."""

    s3.copy_object(
        Bucket=DEST_BUCKET,
        Key=source_key,
        CopySource={
            "Bucket": SOURCE_BUCKET,
            "Key": source_key,
        },
        MetadataDirective="COPY",
        TaggingDirective="COPY",
        **get_encryption_settings(),
    )


def copy_large_file(s3, source_key, file_size):
    """Copy a large object using multipart copy."""

    source = s3.head_object(
        Bucket=SOURCE_BUCKET,
        Key=source_key,
    )

    # Preserve source metadata and content headers.
    upload_options = {
        "Metadata": source.get("Metadata", {}),
    }

    content_fields = [
        "CacheControl",
        "ContentDisposition",
        "ContentEncoding",
        "ContentLanguage",
        "ContentType",
        "Expires",
        "WebsiteRedirectLocation",
    ]

    for field in content_fields:
        if field in source:
            upload_options[field] = source[field]

    # Preserve source object tags.
    tags = s3.get_object_tagging(
        Bucket=SOURCE_BUCKET,
        Key=source_key,
    )["TagSet"]

    if tags:
        upload_options["Tagging"] = urlencode(
            [(tag["Key"], tag["Value"]) for tag in tags]
        )

    upload_options.update(get_encryption_settings())

    upload = s3.create_multipart_upload(
        Bucket=DEST_BUCKET,
        Key=source_key,
        **upload_options,
    )

    upload_id = upload["UploadId"]
    parts = []

    # S3 allows a maximum of 10,000 multipart parts.
    part_size = max(
        PART_SIZE,
        math.ceil(file_size / 10000),
    )

    try:
        for part_number, start in enumerate(
            range(0, file_size, part_size),
            start=1,
        ):
            end = min(start + part_size, file_size) - 1

            response = s3.upload_part_copy(
                Bucket=DEST_BUCKET,
                Key=source_key,
                UploadId=upload_id,
                PartNumber=part_number,
                CopySource={
                    "Bucket": SOURCE_BUCKET,
                    "Key": source_key,
                },
                CopySourceRange=f"bytes={start}-{end}",
            )

            parts.append({
                "PartNumber": part_number,
                "ETag": response["CopyPartResult"]["ETag"],
            })

        s3.complete_multipart_upload(
            Bucket=DEST_BUCKET,
            Key=source_key,
            UploadId=upload_id,
            MultipartUpload={"Parts": parts},
        )

    except Exception:
        # Remove incomplete multipart uploads if copying fails.
        s3.abort_multipart_upload(
            Bucket=DEST_BUCKET,
            Key=source_key,
            UploadId=upload_id,
        )
        raise


def migrate_file(s3, source_key, logger, dry_run=False):
    """Migrate one Parquet object."""

    try:
        if already_copied(s3, source_key):
            logger.info("SKIPPED: %s", source_key)
            return "SKIPPED"

        source = s3.head_object(
            Bucket=SOURCE_BUCKET,
            Key=source_key,
        )

        file_size = source["ContentLength"]

        if dry_run:
            logger.info(
                "DRY RUN: %s (%s bytes)",
                source_key,
                file_size,
            )
            return "DRY_RUN"

        if file_size > MULTIPART_THRESHOLD:
            copy_large_file(
                s3,
                source_key,
                file_size,
            )
        else:
            copy_small_file(
                s3,
                source_key,
            )

        logger.info("SUCCESS: %s", source_key)
        return "SUCCESS"

    except Exception:
        logger.exception("FAILED: %s", source_key)
        return "FAILED"


def migrate_prefix(s3, prefix, logger, dry_run=False):
    """Migrate all Parquet objects under a source prefix."""

    paginator = s3.get_paginator("list_objects_v2")

    results = {
        "SUCCESS": 0,
        "SKIPPED": 0,
        "FAILED": 0,
        "DRY_RUN": 0,
    }

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS,
    ) as executor:

        for page in paginator.paginate(
            Bucket=SOURCE_BUCKET,
            Prefix=prefix,
        ):
            futures = []

            for obj in page.get("Contents", []):
                key = obj["Key"]

                if not key.lower().endswith(".parquet"):
                    continue

                futures.append(
                    executor.submit(
                        migrate_file,
                        s3,
                        key,
                        logger,
                        dry_run,
                    )
                )

            # Process one listing page before moving to the next.
            for future in as_completed(futures):
                result = future.result()
                results[result] += 1

    return results
