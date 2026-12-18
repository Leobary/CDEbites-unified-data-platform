import csv
import io


def export_first_tab_as_csv(sheets, spreadsheet_id):
    """Export the first worksheet in a spreadsheet as UTF-8 CSV."""
    metadata = sheets.spreadsheets().get(
        spreadsheetId=spreadsheet_id,
        fields="sheets.properties",
    ).execute()

    sheet_list = metadata.get("sheets", [])

    if not sheet_list:
        raise ValueError("Spreadsheet contains no worksheets")

    sheet_title = sheet_list[0]["properties"]["title"]

    escaped_title = sheet_title.replace("'", "''")
    cell_range = f"'{escaped_title}'!A:ZZZ"

    response = sheets.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=cell_range,
        valueRenderOption="FORMATTED_VALUE",
    ).execute()

    rows = response.get("values", [])

    csv_buffer = io.StringIO()
    writer = csv.writer(csv_buffer)
    writer.writerows(rows)

    return csv_buffer.getvalue().encode("utf-8"), sheet_title
