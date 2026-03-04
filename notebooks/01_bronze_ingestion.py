"""
Databricks Notebook Skeleton: Bronze ingestion

Expected runtime: Databricks with Auto Loader and Unity Catalog configured.
"""

# Example (Databricks runtime):
#
# from pyspark.sql.functions import current_timestamp, input_file_name
#
# raw_stream = (
#     spark.readStream.format("cloudFiles")
#     .option("cloudFiles.format", "binaryFile")
#     .option("cloudFiles.schemaLocation", "/mnt/intelli-credit/schema/bronze")
#     .load("/mnt/intelli-credit/incoming/")
#     .withColumn("ingested_at", current_timestamp())
#     .withColumn("source_file", input_file_name())
# )
#
# (raw_stream.writeStream
#     .format("delta")
#     .outputMode("append")
#     .option("checkpointLocation", "/mnt/intelli-credit/checkpoints/bronze")
#     .table("intelli_credit.bronze.raw_documents"))
