import boto3

from botocore.config import Config

from common.config import (
    DEST_ROLE_ARN,
    AWS_REGION,
    MAX_POOL_CONNECTIONS,
)


def create_s3_client():
    """
    Assume the destination AWS role and return an S3 client.
    """

    sts = boto3.client("sts")

    response = sts.assume_role(
        RoleArn=DEST_ROLE_ARN,
        RoleSessionName="UnifiedDataLakeIngestion",
    )

    credentials = response["Credentials"]

    session = boto3.Session(
        aws_access_key_id=credentials["AccessKeyId"],
        aws_secret_access_key=credentials["SecretAccessKey"],
        aws_session_token=credentials["SessionToken"],
        region_name=AWS_REGION,
    )

    return session.client(
        "s3",
        config=Config(
            retries={
                "max_attempts": 10,
                "mode": "standard",
            },
            max_pool_connections=MAX_POOL_CONNECTIONS,
        ),
    )
