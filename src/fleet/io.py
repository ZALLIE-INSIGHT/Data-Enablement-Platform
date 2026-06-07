import polars as pl
import duckdb
import os
from pathlib import Path

def read_parquet_file(file_path: Path) -> pl.DataFrame:
    """
    Reads a raw parquet file from disk. If the file doesn't exist,
    returns an empty DataFrame to allow graceful warnings.
    """
    if not file_path.exists():
        return pl.DataFrame()
    
    # Using scan_parquet to leverage Polars LazyFrames for speed
    return pl.scan_parquet(str(file_path)).collect()

def write_to_duckdb(db_path: Path, df: pl.DataFrame, table_name: str) -> int:
    """
    Idempotently writes/replaces a Polars DataFrame into a local DuckDB table.
    Returns the total rows written.
    """
    if df.is_empty():
        return 0
        
    # Open connection to the physical DuckDB file
    conn = duckdb.connect(str(db_path))
    
    try:
        # Register the Polars DataFrame context within DuckDB
        conn.register("source_df", df)
        
        # Idempotent write: drop table if exists and re-create it
        conn.execute(f"DROP TABLE IF EXISTS {table_name};")
        conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM source_df;")
        
        # Count rows written
        result = conn.execute(f"SELECT COUNT(*) FROM {table_name};").fetchone()
        rows_written = result[0] if result else 0
        return rows_written
    finally:
        conn.close()