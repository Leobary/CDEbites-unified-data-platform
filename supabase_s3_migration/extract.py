import pandas as pd

from sqlalchemy import MetaData, Table, select, func


def extract_table(connection, schema, table_name):
    """Extract a complete table and return its source row count."""
    metadata = MetaData()

    table = Table(
        table_name,
        metadata,
        schema=schema,
        autoload_with=connection,
    )

    query = select(table)

    dataframe = pd.read_sql_query(
        query,
        connection,
    )

    source_count = connection.execute(
        select(func.count()).select_from(table)
    ).scalar_one()

    return dataframe, source_count
