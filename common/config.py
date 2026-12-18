import os

# AWS configuration
DEST_BUCKET = os.environ["DEST_BUCKET"]
DEST_ROLE_ARN = os.environ["DEST_ROLE_ARN"]

AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")
DEST_KMS_KEY = os.getenv("DEST_KMS_KEY")

# Shared S3 configuration
LOG_PREFIX = "migration-logs/"

# AWS connection configuration
MAX_POOL_CONNECTIONS = int(
    os.getenv("MAX_POOL_CONNECTIONS", "20")
)
