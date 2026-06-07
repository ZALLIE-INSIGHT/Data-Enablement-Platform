import polars as pl

def transform_fleet_data(
    buses_df: pl.DataFrame, 
    routes_df: pl.DataFrame, 
    trips_df: pl.DataFrame
) -> pl.DataFrame:
    """
    Transforms the fleet data frames using pure Polars logic:
    - Filters for 'completed' trips
    - Calculates duration in minutes handling localized timezones
    - Calculates outliers (>3 sigma) for routes with >= 3 trips
    - Joins bus and route dimensions onto facts
    """
    if trips_df.is_empty():
        return pl.DataFrame()

    # 1. Filter for completed trips only
    completed_trips = trips_df.filter(pl.col("status") == "completed")
    
    if completed_trips.is_empty():
        return pl.DataFrame()

    # 2. Calculate trip duration in minutes (handles localized timezone offsets cleanly)
    trips_with_duration = completed_trips.with_columns(
        ((pl.col("ended_at") - pl.col("started_at")).dt.total_milliseconds() / 60000.0)
        .alias("trip_duration_minutes")
    )

    # 3. Calculate mean and stddev per route to find outliers
    # We filter groups to only include routes with 3 or more trips
    route_stats = (
        trips_with_duration.group_by("route_id")
        .agg(
            pl.len().alias("trip_count"),
            pl.col("trip_duration_minutes").mean().alias("route_mean"),
            pl.col("trip_duration_minutes").std().alias("route_stddev")
        )
    )

    # 4. Join stats back to trips and apply conditional outlier logic
    trips_with_stats = trips_with_duration.join(route_stats, on="route_id", how="left")

    trips_flagged = trips_with_stats.with_columns(
        pl.when((pl.col("trip_count") >= 3) & 
                ((pl.col("trip_duration_minutes") - pl.col("route_mean")).abs() > 3 * pl.col("route_stddev")))
        .then(True)
        .otherwise(False)
        .alias("is_outlier")
    )

    # 5. Final flat denormalized star-schema frame
    final_fct_trip = (
        trips_flagged.join(buses_df, on="bus_id", how="left")
        .join(routes_df, on="route_id", how="left")
        .select([
            "trip_id", "route_id", "bus_id", "started_at", "ended_at", 
            "passengers", "status", "trip_duration_minutes", "is_outlier"
        ])
    )

    return final_fct_trip