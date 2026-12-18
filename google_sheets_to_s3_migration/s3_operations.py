import re

from common.config import DEST_BUCKET, DEST_KMS_KEY

from .config import S3_PREFIX


def upload_to_s3(s3, file_name, spreadsheet_id, csv_data):
    """Upload exported CSV data to the destination S3 bucket."""
    safe_name = re.sub(
        r"[^A-Za-z0-9._-]",
        "_",
        file_name,
    )

    s3_key = (
        f"{S3_PREFIX}{safe_name}_{spreadsheet_id}.csv"
    )

    extra_args = {
        "ContentType": "text/csv",
    }

    if DEST_KMS_KEY:
        extra_args.update({
            "ServerSideEncryption": "aws:kms",
            "SSEKMSKeyId": DEST_KMS_KEY,
        })

    s3.put_object(
        Bucket=DEST_BUCKET,
        Key=s3_key,
        Body=csv_data,
        **extra_args,
    )

    return s3_key
