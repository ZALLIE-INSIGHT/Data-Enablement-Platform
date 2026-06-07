import polars as pl
import logging

logger = logging.getLogger("fleet.validate")

def validate_and_deduplicate(df: pl.DataFrame, pk_col: str, name: str) -> pl.DataFrame:
    """
    Checks if a DataFrame is empty, logs a warning if it is, 
    and deduplicates rows on the fly based on the primary key column.
    """
    if df.is_empty():
        logger.warning(f"Source dataset '{name}' is empty.")
        return df

    # Check for duplicates on the primary key
    total_rows = df.height
    deduped_df = df.unique(subset=[pk_col], keep="last")
    
    dup_count = total_rows - deduped_df.height
    if dup_count > 0:
        logger.info(f"Deduplicated {dup_count} rows from '{name}' based on key '{pk_col}'.")
        
    return deduped_df