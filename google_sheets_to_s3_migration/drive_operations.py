from .config import GOOGLE_FOLDER_ID


def list_google_sheets(drive):
    """List all Google Sheets files in the configured Drive folder."""
    files = []
    page_token = None

    while True:
        response = drive.files().list(
            q=(
                f"'{GOOGLE_FOLDER_ID}' in parents "
                "and mimeType = "
                "'application/vnd.google-apps.spreadsheet' "
                "and trashed = false"
            ),
            fields="nextPageToken, files(id, name)",
            pageSize=100,
            pageToken=page_token,
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
        ).execute()

        files.extend(response.get("files", []))
        page_token = response.get("nextPageToken")

        if not page_token:
            break

    return files
