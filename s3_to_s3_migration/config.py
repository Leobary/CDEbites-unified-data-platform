import os

# Source bucket
SOURCE_BUCKET = os.environ["SOURCE_BUCKET"]

# Data prefixes to migrate
SOURCE_PREFIXES = [
    "app_events/",
    "driver_gps_pings/",
]

# Migration settings
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "8"))

# Objects larger than 5 GiB use multipart copy
MULTIPART_THRESHOLD = 5 * 1024**3

# Multipart copy chunk size: 128 MiB
PART_SIZE = 128 * 1024**2
