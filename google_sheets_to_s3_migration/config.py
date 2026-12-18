import os

GOOGLE_FOLDER_ID = os.environ["GOOGLE_FOLDER_ID"]
GOOGLE_SERVICE_ACCOUNT_FILE = os.environ[
    "GOOGLE_SERVICE_ACCOUNT_FILE"
]

GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]

S3_PREFIX = "raw/google-sheets/"
