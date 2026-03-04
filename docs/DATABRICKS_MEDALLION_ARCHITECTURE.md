# Databricks Medallion Architecture - Intelli-Credit 3.0

This document makes the Databricks architecture explicit for judge-facing explainability.

## Bronze Layer

- Raw document binaries (`PDF`, `DOCX`, scans)
- Raw GST payloads (`GSTR-1`, `GSTR-2A`, `GSTR-3B`, `GSTR-9`)
- Raw bank statement files (CSV, XLSX, PDF)
- Raw MCA/CIBIL/market intelligence dumps

Characteristics:

- Immutable append-only landing
- File-level lineage and ingestion timestamp
- Unity Catalog access control

## Silver Layer

- OCR-extracted text
- Parsed tables and normalized fields
- Entity resolution for company/promoter aliases
- Field-level extraction confidence

Quality rules:

- Required fields present (company identifiers, period labels)
- Numeric field validation (amount parsing, date sanity)
- OCR quality thresholds

## Gold Layer

- Credit feature store (financial ratios, GST compliance, legal risk, bank behavior)
- Scoring-ready vectors for ML inference
- Explainability records (feature contribution snapshots)
- Recommendation evidence chain payload

Serving outputs:

- API scoring endpoints
- Dashboard analytics
- CAM generation inputs

## MLOps and Governance

- MLflow model registry for score model versions
- Drift metrics on key feature distributions
- Unity Catalog lineage from raw source to recommendation output
- Databricks Vector Search index for RAG-style retrieval over parsed documents

## Suggested Notebook Flow

1. `notebooks/01_bronze_ingestion.py`
2. `notebooks/02_silver_processing.py`
3. `notebooks/03_gold_features.py`
4. `notebooks/04_ml_training.py`
