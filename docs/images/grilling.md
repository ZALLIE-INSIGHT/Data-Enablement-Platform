# Fleet ETL Grilling Transcript

## 1. Missing Files Behavior
- **Decision**: Log a warning and exit gracefully instead of crashing the pipeline.

## 2. Duplicate Keys
- **Decision**: Deduplicate on the fly, keeping the last record matching the primary keys (`bus_id`, `route_id`, `trip_id`).

## 3. Outlier Threshold Constraints
- **Decision**: Skip outlier checks (`is_outlier = False`) for low-volume routes containing fewer than 3 completed trips.

## 4. Timezone Profiling
- **Decision**: Handle localized timezones explicitly when evaluating start and end timestamps.