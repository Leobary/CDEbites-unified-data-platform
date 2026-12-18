import json
import uuid


def transform_dataframe(dataframe):
    """Convert complex values and UUIDs into Parquet-compatible values."""
    dataframe = dataframe.copy()

    for column in dataframe.columns:
        dataframe[column] = dataframe[column].map(
            lambda value: (
                json.dumps(value, default=str)
                if isinstance(value, (dict, list))
                else str(value)
                if isinstance(value, uuid.UUID)
                else value
            )
        )

    return dataframe


def dataframe_to_parquet(dataframe):
    """Convert a DataFrame into Snappy-compressed Parquet bytes."""
    dataframe = transform_dataframe(dataframe)

    return dataframe.to_parquet(
        engine="pyarrow",
        compression="snappy",
        index=False,
    )
