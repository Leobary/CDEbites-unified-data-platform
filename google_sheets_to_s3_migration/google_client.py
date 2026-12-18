from google.oauth2 import service_account
from googleapiclient.discovery import build

from .config import (
    GOOGLE_SERVICE_ACCOUNT_FILE,
    GOOGLE_SCOPES,
)


def create_google_services():
    """Create authenticated Google Drive and Sheets services."""
    credentials = service_account.Credentials.from_service_account_file(
        GOOGLE_SERVICE_ACCOUNT_FILE,
        scopes=GOOGLE_SCOPES,
    )

    drive = build(
        "drive",
        "v3",
        credentials=credentials,
    )

    sheets = build(
        "sheets",
        "v4",
        credentials=credentials,
    )

    return drive, sheets
