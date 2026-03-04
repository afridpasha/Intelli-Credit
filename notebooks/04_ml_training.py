"""
Databricks Notebook Skeleton: ML training and registration

Train credit-risk model and register to MLflow model registry.
"""

# Example:
#
# import mlflow
# from sklearn.model_selection import train_test_split
#
# features = spark.table("intelli_credit.gold.credit_features").toPandas()
# X = features.drop(columns=["target_default"])
# y = features["target_default"]
#
# X_train, X_test, y_train, y_test = train_test_split(
#     X, y, test_size=0.2, random_state=42, stratify=y
# )
#
# with mlflow.start_run():
#     # Train LightGBM / XGBoost ensemble
#     # Log metrics, params, and artifacts (e.g., SHAP plots)
#     # mlflow.sklearn.log_model(model, "model")
#     pass
