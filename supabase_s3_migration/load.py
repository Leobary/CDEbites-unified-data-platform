import hashlib
import json

from common.config import DEST_BUCKET, DEST_KMS_KEY


def get_encryption_settings():
    """Return destination encryption settings."""
    if not DEST_KMS_KEY:
        return {}

    return {
        "ServerSideEncryption": "aws:kms",
        "SSEKMSKeyId": DEST_KMS_KEY,
    }


def upload_to_s3(s3, parquet_data, s3_key):
    """Upload Parquet data and verify the uploaded object size."""
    checksum = hashlib.sha256(parquet_data).hexdigest()

    s3.put_object(
        Bucket=DEST_BUCKET,
        Key=s3_key,
        Body=parquet_data,
        ContentType="application/vnd.apache.parquet",
        **get_encryption_settings(),
    )

    response = s3.head_object(
        Bucket=DEST_BUCKET,
        Key=s3_key,
    )

    if response["ContentLength"] != len(parquet_data):
        raise RuntimeError(
            f"Upload verification failed: {s3_key}"
        )

    return {
        "s3_key": s3_key,
        "file_size": len(parquet_data),
        "sha256": checksum,
    }


def upload_manifest_to_s3(s3, manifest, manifest_key):
    """Upload the migration manifest as JSON."""
    manifest_data = json.dumps(
        manifest,
        indent=4,
    ).encode("utf-8")

    s3.put_object(
        Bucket=DEST_BUCKET,
        Key=manifest_key,
        Body=manifest_data,
        ContentType="application/json",
        **get_encryption_settings(),
    )
