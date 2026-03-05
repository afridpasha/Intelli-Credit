import base64
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from openai import OpenAI

from config import settings


class LiveConnectorError(RuntimeError):
    """Raised when a live integration call fails or is misconfigured."""


class MistralOCRConnector:
    """Mistral OCR 3 connector (primary OCR engine)."""

    def __init__(self):
        self.api_key = settings.mistral_api_key
        self.endpoint = settings.mistral_ocr_endpoint.rstrip("/")
        self.model = settings.mistral_ocr_model

    def is_configured(self) -> bool:
        return bool(self.api_key and self.endpoint and self.model)

    def extract_markdown(self, pdf_bytes: bytes) -> Dict[str, Any]:
        if not self.is_configured():
            raise LiveConnectorError(
                "Mistral OCR is not configured. Set MISTRAL_API_KEY and MISTRAL_OCR_ENDPOINT."
            )

        encoded = base64.b64encode(pdf_bytes).decode("utf-8")
        payload = {
            "model": self.model,
            "document": {
                "type": "document_url",
                "document_url": f"data:application/pdf;base64,{encoded}",
            },
            "include_image_base64": False,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        response = requests.post(
            self.endpoint,
            headers=headers,
            json=payload,
            timeout=settings.live_provider_timeout_sec,
        )
        if response.status_code >= 300:
            raise LiveConnectorError(
                f"Mistral OCR request failed ({response.status_code}): {response.text[:400]}"
            )

        data = response.json()
        pages = data.get("pages", [])
        markdown_text = "\n\n".join(
            (page.get("markdown") or page.get("text") or "").strip() for page in pages
        ).strip()
        return {"text": markdown_text, "raw": data, "pages": len(pages)}


class AzureDocumentIntelligenceConnector:
    """Azure Document Intelligence connector (table/form extraction)."""

    def __init__(self):
        self.endpoint = (settings.azure_di_endpoint or "").rstrip("/")
        self.api_key = settings.azure_di_key
        self.model_id = settings.azure_di_model_id
        self.api_version = settings.azure_di_api_version

    def is_configured(self) -> bool:
        return bool(self.endpoint and self.api_key and self.model_id and self.api_version)

    def analyze_layout(self, document_bytes: bytes, mime_type: str = "application/pdf") -> Dict[str, Any]:
        if not self.is_configured():
            raise LiveConnectorError(
                "Azure Document Intelligence is not configured. Set AZURE_DI_ENDPOINT and AZURE_DI_KEY."
            )

        base = self.endpoint
        analyze_path_candidates = [
            (
                f"{base}/documentintelligence/documentModels/{self.model_id}:analyze"
                f"?api-version={self.api_version}&outputContentFormat=markdown"
            ),
            (
                f"{base}/formrecognizer/documentModels/{self.model_id}:analyze"
                f"?api-version={self.api_version}&outputContentFormat=markdown"
            ),
        ]
        headers = {
            "Ocp-Apim-Subscription-Key": self.api_key,
            "Content-Type": mime_type,
        }

        operation_location: Optional[str] = None
        last_error = ""
        for analyze_url in analyze_path_candidates:
            try:
                response = requests.post(
                    analyze_url,
                    headers=headers,
                    data=document_bytes,
                    timeout=settings.live_provider_timeout_sec,
                )
            except Exception as exc:
                last_error = str(exc)
                continue

            if response.status_code not in (200, 201, 202):
                last_error = response.text[:400]
                continue

            operation_location = response.headers.get("operation-location") or response.headers.get(
                "Operation-Location"
            )
            if response.status_code in (200, 201):
                data = response.json()
                return self._parse_result(data)
            if operation_location:
                break

        if not operation_location:
            raise LiveConnectorError(
                "Azure DI analyze call failed. "
                f"Endpoint/model/api-version may be incorrect. Last error: {last_error}"
            )

        poll_headers = {"Ocp-Apim-Subscription-Key": self.api_key}
        started_at = time.time()
        while True:
            if time.time() - started_at > settings.azure_di_poll_timeout_sec:
                raise LiveConnectorError("Azure DI polling timed out.")

            poll_response = requests.get(
                operation_location,
                headers=poll_headers,
                timeout=settings.live_provider_timeout_sec,
            )
            if poll_response.status_code >= 300:
                raise LiveConnectorError(
                    f"Azure DI polling failed ({poll_response.status_code}): {poll_response.text[:400]}"
                )

            payload = poll_response.json()
            status = (payload.get("status") or "").lower()
            if status == "succeeded":
                return self._parse_result(payload)
            if status in {"failed", "partiallyfailed"}:
                raise LiveConnectorError(f"Azure DI analyze failed: {json.dumps(payload)[:700]}")

            time.sleep(settings.azure_di_poll_interval_sec)

    def _parse_result(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        result = payload.get("analyzeResult", payload)
        content = result.get("content", "")
        tables = result.get("tables", [])
        return {"text": content or "", "tables": tables or [], "raw": payload}


class PaddleOCRConnector:
    """PaddleOCR regional language fallback."""

    def __init__(self):
        self.enabled = settings.enable_paddle_ocr
        self._engine = None

    def is_configured(self) -> bool:
        if not self.enabled:
            return False
        try:
            from paddleocr import PaddleOCR  # type: ignore

            if self._engine is None:
                self._engine = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            return True
        except Exception:
            return False

    def extract_from_image(self, image_path: str) -> str:
        if not self.is_configured():
            raise LiveConnectorError(
                "PaddleOCR is not available. Install paddleocr and set ENABLE_PADDLE_OCR=true."
            )

        result = self._engine.ocr(image_path, cls=True)  # type: ignore[attr-defined]
        lines: List[str] = []
        for page in result or []:
            for item in page or []:
                if len(item) >= 2 and isinstance(item[1], (list, tuple)):
                    lines.append(str(item[1][0]))
        return "\n".join(lines).strip()


class OpenAIMultimodalConnector:
    """OpenAI Whisper + GPT-4o vision connector."""

    def __init__(self):
        self.api_key = settings.openai_api_key
        self.vision_model = settings.vision_model
        self.extraction_model = settings.llm_model
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def is_configured(self) -> bool:
        return self.client is not None

    def transcribe_audio(self, audio_path: str) -> str:
        if not self.client:
            raise LiveConnectorError("OpenAI is not configured. Set OPENAI_API_KEY.")
        with open(audio_path, "rb") as audio_file:
            transcript = self.client.audio.transcriptions.create(
                model=settings.whisper_model,
                file=audio_file,
            )
        return (getattr(transcript, "text", None) or "").strip()

    def assess_equipment_photo(self, image_path: str) -> Dict[str, Any]:
        if not self.client:
            raise LiveConnectorError("OpenAI is not configured. Set OPENAI_API_KEY.")

        image_bytes = Path(image_path).read_bytes()
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        prompt = (
            "Analyze this factory/site-visit image for equipment condition and operational risk. "
            "Return strict JSON with keys: equipment_condition, maintenance_signal, safety_signal, "
            "utilization_estimate_percent, risk_flags(list)."
        )

        response = self.client.responses.create(
            model=self.vision_model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {
                            "type": "input_image",
                            "image_url": f"data:image/jpeg;base64,{b64}",
                        },
                    ],
                }
            ],
            max_output_tokens=500,
        )
        text_output = (response.output_text or "").strip()
        if not text_output:
            return {
                "equipment_condition": "unknown",
                "maintenance_signal": "unknown",
                "safety_signal": "unknown",
                "utilization_estimate_percent": None,
                "risk_flags": [],
                "raw_text": "",
            }

        try:
            return json.loads(text_output)
        except Exception:
            return {
                "equipment_condition": "unknown",
                "maintenance_signal": "unknown",
                "safety_signal": "unknown",
                "utilization_estimate_percent": None,
                "risk_flags": [],
                "raw_text": text_output,
            }

    def extract_site_visit_fields(
        self,
        transcription: str,
        image_assessment: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if not self.client:
            raise LiveConnectorError("OpenAI is not configured. Set OPENAI_API_KEY.")

        prompt = (
            "You are a corporate credit site-visit extraction engine.\n"
            "Given transcription and optional image assessment, return strict JSON with keys:\n"
            "capacity_utilization, workforce_signal, inventory_signal, equipment_signal, risk_flags.\n"
            "Use concise values. risk_flags must be a list of short strings."
        )
        payload = {
            "transcription": transcription,
            "image_assessment": image_assessment or {},
        }
        response = self.client.responses.create(
            model=self.extraction_model,
            input=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(payload)},
            ],
            max_output_tokens=500,
        )
        text_output = (response.output_text or "").strip()
        try:
            return json.loads(text_output)
        except Exception as exc:
            raise LiveConnectorError(f"Failed to parse structured site-visit fields: {exc}") from exc


class GSTLiveConnector:
    """Live GST provider connector."""

    def __init__(self):
        self.base_url = (settings.gst_provider_base_url or "").rstrip("/")
        self.token = settings.gst_provider_token
        self.endpoint = settings.gst_provider_returns_endpoint

    def is_configured(self) -> bool:
        return bool(self.base_url and self.token and self.endpoint)

    def fetch_returns(self, gstin: str, period_from: Optional[str], period_to: Optional[str]) -> Dict[str, Any]:
        if not self.is_configured():
            raise LiveConnectorError(
                "GST provider is not configured. Set GST_PROVIDER_BASE_URL and GST_PROVIDER_TOKEN."
            )
        url = f"{self.base_url}{self.endpoint}"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
        params = {"gstin": gstin}
        if period_from:
            params["period_from"] = period_from
        if period_to:
            params["period_to"] = period_to
        response = requests.get(url, headers=headers, params=params, timeout=settings.live_provider_timeout_sec)
        if response.status_code >= 300:
            raise LiveConnectorError(
                f"GST provider request failed ({response.status_code}): {response.text[:400]}"
            )
        return response.json()


class CIBILLiveConnector:
    """Live CIBIL API connector."""

    def __init__(self):
        self.base_url = (settings.cibil_api_base_url or "").rstrip("/")
        self.api_key = settings.cibil_api_key
        self.endpoint = settings.cibil_api_report_endpoint

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.endpoint)

    def fetch_report(self, company_name: str, pan: Optional[str] = None) -> Dict[str, Any]:
        if not self.is_configured():
            raise LiveConnectorError(
                "CIBIL API is not configured. Set CIBIL_API_BASE_URL and CIBIL_API_KEY."
            )
        url = f"{self.base_url}{self.endpoint}"
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"}
        payload = {"company_name": company_name}
        if pan:
            payload["pan"] = pan
        response = requests.post(url, headers=headers, json=payload, timeout=settings.live_provider_timeout_sec)
        if response.status_code >= 300:
            raise LiveConnectorError(
                f"CIBIL API request failed ({response.status_code}): {response.text[:400]}"
            )
        return response.json()


class MCALiveConnector:
    """Live MCA filings/charge registry connector."""

    def __init__(self):
        self.base_url = (settings.mca_api_base_url or "").rstrip("/")
        self.api_key = settings.mca_api_key
        self.charges_endpoint = settings.mca_api_charges_endpoint

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.charges_endpoint)

    def fetch_charges(self, cin: str) -> Dict[str, Any]:
        if not self.is_configured():
            raise LiveConnectorError("MCA API is not configured. Set MCA_API_BASE_URL and MCA_API_KEY.")
        url = f"{self.base_url}{self.charges_endpoint}"
        headers = {"x-api-key": self.api_key, "Accept": "application/json"}
        response = requests.get(url, headers=headers, params={"cin": cin}, timeout=settings.live_provider_timeout_sec)
        if response.status_code >= 300:
            raise LiveConnectorError(f"MCA API failed ({response.status_code}): {response.text[:400]}")
        return response.json()


class ECourtsLiveConnector:
    """Live eCourts connector for litigation search."""

    def __init__(self):
        self.base_url = (settings.ecourts_api_base_url or "").rstrip("/")
        self.api_key = settings.ecourts_api_key
        self.search_endpoint = settings.ecourts_api_search_endpoint

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.search_endpoint)

    def search_cases(self, party_name: str) -> Dict[str, Any]:
        if not self.is_configured():
            raise LiveConnectorError(
                "eCourts API is not configured. Set ECOURTS_API_BASE_URL and ECOURTS_API_KEY."
            )
        url = f"{self.base_url}{self.search_endpoint}"
        headers = {"x-api-key": self.api_key, "Accept": "application/json"}
        response = requests.get(
            url,
            headers=headers,
            params={"party_name": party_name},
            timeout=settings.live_provider_timeout_sec,
        )
        if response.status_code >= 300:
            raise LiveConnectorError(
                f"eCourts API failed ({response.status_code}): {response.text[:400]}"
            )
        return response.json()


class DatabricksRuntimeConnector:
    """Databricks SQL + Jobs connector for Silver layer persistence."""

    def __init__(self):
        self.host = (settings.databricks_host or "").rstrip("/")
        self.token = settings.databricks_token
        self.warehouse_id = settings.databricks_sql_warehouse_id
        self.silver_table = settings.databricks_silver_table
        self.job_id = settings.databricks_agent1_job_id

    def is_configured(self) -> bool:
        return bool(self.host and self.token and (self.warehouse_id or self.job_id))

    def persist_silver_payload(self, application_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not self.host or not self.token:
            raise LiveConnectorError(
                "Databricks runtime is not configured. Set DATABRICKS_HOST and DATABRICKS_TOKEN."
            )

        result: Dict[str, Any] = {"application_id": application_id}
        if self.warehouse_id:
            statement_id = self._insert_with_sql_statement(application_id, payload)
            result["sql_statement_id"] = statement_id

        if self.job_id:
            run_id = self._trigger_agent1_job(application_id, payload)
            result["job_run_id"] = run_id

        if not result.get("sql_statement_id") and not result.get("job_run_id"):
            raise LiveConnectorError(
                "Databricks configured without SQL warehouse or Agent1 job id."
            )
        result["status"] = "submitted"
        return result

    def _insert_with_sql_statement(self, application_id: str, payload: Dict[str, Any]) -> str:
        sql_endpoint = f"{self.host}/api/2.0/sql/statements"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        payload_json = json.dumps(payload).replace("'", "''")
        statement = (
            f"INSERT INTO {self.silver_table} (application_id, ingested_at, payload_json) "
            f"VALUES ('{application_id}', current_timestamp(), parse_json('{payload_json}'))"
        )
        body = {"warehouse_id": self.warehouse_id, "statement": statement}
        response = requests.post(sql_endpoint, headers=headers, json=body, timeout=settings.live_provider_timeout_sec)
        if response.status_code >= 300:
            raise LiveConnectorError(
                f"Databricks SQL statement failed ({response.status_code}): {response.text[:400]}"
            )
        data = response.json()
        statement_id = data.get("statement_id")
        if not statement_id:
            raise LiveConnectorError(f"Databricks SQL response missing statement_id: {data}")
        return statement_id

    def _trigger_agent1_job(self, application_id: str, payload: Dict[str, Any]) -> int:
        jobs_endpoint = f"{self.host}/api/2.1/jobs/run-now"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        body = {
            "job_id": self.job_id,
            "notebook_params": {
                "application_id": application_id,
                "agent1_payload_json": json.dumps(payload),
            },
        }
        response = requests.post(jobs_endpoint, headers=headers, json=body, timeout=settings.live_provider_timeout_sec)
        if response.status_code >= 300:
            raise LiveConnectorError(
                f"Databricks job trigger failed ({response.status_code}): {response.text[:400]}"
            )
        data = response.json()
        run_id = data.get("run_id")
        if run_id is None:
            raise LiveConnectorError(f"Databricks run-now response missing run_id: {data}")
        return int(run_id)
