def validate_table(table_name, source_count, uploaded_count):
    """Compare source and extracted row counts."""
    result = {
        "table": table_name,
        "source_count": source_count,
        "uploaded_count": uploaded_count,
        "status": "SUCCESS",
    }

    if source_count != uploaded_count:
        result["status"] = "FAILED"

    return result
