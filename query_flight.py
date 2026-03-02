from pyspark.sql import SparkSession
import os

# Path to the Iceberg Spark Runtime JAR
# This will be provided via spark-submit --jars
jar_path = os.environ.get("ICEBERG_JAR", "iceberg-spark-runtime-4.1_2.13-0.1.0-SNAPSHOT.jar")

spark = (SparkSession.builder
    .appName("IcebergArrowFlightTest")
    # Configure REST Catalog
    .config("spark.sql.catalog.rest", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.rest.type", "rest")
    .config("spark.sql.catalog.rest.uri", "http://localhost:8181")
    .config("spark.sql.catalog.rest.use-flight", "true") # Use our new property
    .config("spark.hadoop.fs.flight.impl", "org.apache.iceberg.hadoop.FlightFileSystem") # Use new package
    .config("spark.sql.iceberg.locality.enabled", "true") # Locality should work now
    .getOrCreate())

print("Querying table via Arrow Flight...")
df = spark.table("rest.default.arrow_table")
df.show()

spark.stop()
