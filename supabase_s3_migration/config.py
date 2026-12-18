import os

SUPABASE_HOST = os.environ["SUPABASE_HOST"]
SUPABASE_PORT = int(os.getenv("SUPABASE_PORT", "5432"))
SUPABASE_DATABASE = os.getenv("SUPABASE_DATABASE")
SUPABASE_USER = os.environ["SUPABASE_USER"]
SUPABASE_PASSWORD = os.environ["SUPABASE_PASSWORD"]

SOURCE_SCHEMA = os.getenv("SOURCE_SCHEMA")

TABLES = [
    table.strip()
    for table in os.environ["TABLES"].split(",")
    if table.strip()
]
