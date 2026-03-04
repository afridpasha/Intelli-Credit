"""
Databricks Notebook Skeleton: Gold feature generation

Builds scoring-ready feature tables from Silver entities.
"""

# Example:
#
# silver = spark.table("intelli_credit.silver.parsed_credit_entities")
#
# gold_features = (
#     silver
#     .groupBy("application_id")
#     .agg(
#         # compute DSCR, D/E, GST deltas, bank quality features, etc.
#     )
# )
#
# gold_features.write.format("delta").mode("overwrite").saveAsTable(
#     "intelli_credit.gold.credit_features"
# )
