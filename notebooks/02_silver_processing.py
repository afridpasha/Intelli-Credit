"""
Databricks Notebook Skeleton: Silver processing

Transforms raw documents into parsed and normalized entities.
"""

# Example quality-enforced pipeline (Delta Live Tables):
#
# import dlt
# from pyspark.sql.functions import col
#
# @dlt.table(name="silver_parsed_documents")
# @dlt.expect("has_text", "length(extracted_text) > 100")
# def silver_documents():
#     bronze = dlt.read("bronze_raw_documents")
#     return (
#         bronze
#         .withColumn("doc_type", col("metadata.doc_type"))
#         .withColumn("entity_id", col("metadata.entity_id"))
#     )
