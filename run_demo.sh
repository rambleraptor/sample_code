#!/bin/bash

# Set base directory
BASE_DIR="/Users/alexstephen/src/tries/2026-02-05-flight-test"
ICEBERG_REPO="/Users/alexstephen/worktrees/arrow-flight-poc"

# 1. Build Iceberg with Arrow Flight changes
echo "Building Iceberg Spark Runtime JAR..."
cd "$ICEBERG_REPO"
./gradlew clean :iceberg-spark:iceberg-spark-runtime-4.1_2.13:assemble -x test

# Find the built JAR
JAR_PATH=$(find "$ICEBERG_REPO/spark/v4.1/spark-runtime/build/libs" -name "iceberg-spark-runtime-4.1_2.13-*.jar" | grep -v "javadoc" | grep -v "sources" | grep -v "tests" | head -n 1)

if [ -z "$JAR_PATH" ]; then
    echo "Error: Could not find Iceberg Spark Runtime JAR"
    exit 1
fi

echo "Found JAR: $JAR_PATH"

# 2. Start Flight RPC Server
echo "Starting Flight RPC Server..."
cd "$BASE_DIR"
uv run python flight_server.py &
FLIGHT_PID=$!

# 3. Start Python REST Catalog
echo "Starting Iceberg REST Catalog..."
uv run python rest_catalog.py &
REST_PID=$!

# Give servers time to start
sleep 5

# 4. Run Spark Query
echo "Running Spark Query..."
export ICEBERG_JAR="$JAR_PATH"
spark-submit --jars "$JAR_PATH" \
  --conf "spark.hadoop.fs.flight.impl=org.apache.iceberg.arrow.FlightFileSystem" \
  query_flight.py

# 5. Cleanup
echo "Cleaning up..."
kill $FLIGHT_PID
kill $REST_PID

echo "Done!"
