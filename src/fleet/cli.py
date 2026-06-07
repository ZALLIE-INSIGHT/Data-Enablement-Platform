import typer
from pathlib import Path
import logging
from fleet.io import read_parquet_file, write_to_duckdb
from fleet.validate import validate_and_deduplicate
from fleet.transform import transform_fleet_data

# Set up clean logging output
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("fleet.cli")

app = typer.Typer(help="Fleet Transportation Operational Analytical Layer ETL CLI")

@app.command(name="run")
def run_etl(
    input_dir: Path = typer.Option(Path("./data/raw"), "--input", "-i", help="Directory containing raw Parquet files"),
    output_db: Path = typer.Option(Path("fleet.duckdb"), "--output", "-o", help="Path to output DuckDB file")
):
    """
    Runs the end-to-end Fleet ETL data pipeline.
    """
    logger.info("Starting Fleet ETL processing pipeline...")

    # 1. Read Raw Source Files
    buses_raw = read_parquet_file(input_dir / "buses.parquet")
    routes_raw = read_parquet_file(input_dir / "routes.parquet")
    trips_raw = read_parquet_file(input_dir / "trips.parquet")

    # 2. Validate and Deduplicate Data on the fly
    buses_clean = validate_and_deduplicate(buses_raw, pk_col="bus_id", name="buses")
    routes_clean = validate_and_deduplicate(routes_raw, pk_col="route_id", name="routes")
    trips_clean = validate_and_deduplicate(trips_raw, pk_col="trip_id", name="trips")

    # 3. Transform data using Polars
    logger.info("Transforming fleet datasets and calculating route metrics...")
    fct_trip_df = transform_fleet_data(buses_clean, routes_clean, trips_clean)

    # 4. Load Star-Schema into DuckDB
    logger.info(f"Loading dimensions and facts into analytical layer: {output_db}")
    
    buses_loaded = write_to_duckdb(output_db, buses_clean, "dim_bus")
    routes_loaded = write_to_duckdb(output_db, routes_clean, "dim_route")
    trips_loaded = write_to_duckdb(output_db, fct_trip_df, "fct_trip")

    # Calculate summary metrics for output message
    outlier_count = 0
    if not fct_trip_df.is_empty():
        outlier_count = fct_trip_df.filter(fct_trip_df["is_outlier"] == True).height

    # 5. Emit one-line summary
    logger.info(
        f"ETL COMPLETE | Loaded: dim_bus ({buses_loaded} rows), "
        f"dim_route ({routes_loaded} rows), fct_trip ({trips_loaded} rows) | "
        f"Outliers Detected: {outlier_count}"
    )

if __name__ == "__main__":
    app()