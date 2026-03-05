import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import PyPDF2
import pdfplumber

from cibil_parser import CIBILParser
from config import settings
from external_connectors import (
    AzureDocumentIntelligenceConnector,
    LiveConnectorError,
    MistralOCRConnector,
    PaddleOCRConnector,
)

try:
    from langdetect import detect as detect_language
except Exception:  # pragma: no cover
    detect_language = None


class DocumentParser:
    """
    Sub-task 1A Universal Document Parser:
    Mistral OCR 3 (primary) -> Azure DI (forms/tables) -> PaddleOCR regional fallback.
    """

    def __init__(self):
        self.supported_formats = [".pdf", ".docx", ".png", ".jpg", ".jpeg", ".tiff"]
        self.cibil_parser = CIBILParser()
        self.mistral = MistralOCRConnector()
        self.azure = AzureDocumentIntelligenceConnector()
        self.paddle = PaddleOCRConnector()

    def parse_pdf(self, file_path: str, use_live_ocr: bool = True) -> Dict[str, Any]:
        result = {
            "text": "",
            "tables": [],
            "metadata": {},
            "page_count": 0,
            "language": "unknown",
            "ocr_quality_score": 0.0,
            "ocr_engine": "native",
            "warnings": [],
            "provider_trace": [],
        }

        path = Path(file_path)
        if not path.exists():
            result["warnings"].append(f"File not found: {file_path}")
            return result

        pdf_bytes = path.read_bytes()

        # Native extraction baseline.
        native_text = self._extract_native_text(file_path, result)
        native_quality = self.estimate_ocr_quality(native_text)
        chosen_text = native_text
        chosen_engine = "native"

        # Live OCR chain.
        if use_live_ocr:
            mistral_text = ""
            if self.mistral.is_configured():
                try:
                    mistral_res = self.mistral.extract_markdown(pdf_bytes)
                    mistral_text = mistral_res.get("text", "")
                    result["provider_trace"].append("mistral_ocr")
                except LiveConnectorError as exc:
                    result["warnings"].append(str(exc))
            else:
                result["warnings"].append("Mistral OCR not configured; skipped.")

            mistral_quality = self.estimate_ocr_quality(mistral_text)
            if mistral_quality > native_quality and mistral_text:
                chosen_text = mistral_text
                chosen_engine = "mistral_ocr_3"

            if self.azure.is_configured():
                try:
                    azure_res = self.azure.analyze_layout(pdf_bytes)
                    azure_text = azure_res.get("text", "")
                    azure_tables = azure_res.get("tables", [])
                    result["provider_trace"].append("azure_document_intelligence")
                    if azure_tables:
                        result["tables"] = azure_tables
                    azure_quality = self.estimate_ocr_quality(azure_text)
                    if azure_quality > self.estimate_ocr_quality(chosen_text):
                        chosen_text = azure_text
                        chosen_engine = "azure_document_intelligence"
                except LiveConnectorError as exc:
                    result["warnings"].append(str(exc))
            else:
                result["warnings"].append("Azure DI not configured; skipped.")

            # Regional language fallback only if quality remains weak.
            if self.estimate_ocr_quality(chosen_text) < 0.55:
                paddle_text = self._try_paddle_fallback(file_path, result)
                paddle_quality = self.estimate_ocr_quality(paddle_text)
                if paddle_quality > self.estimate_ocr_quality(chosen_text):
                    chosen_text = paddle_text
                    chosen_engine = "paddleocr_fallback"

        result["text"] = chosen_text or native_text
        result["ocr_engine"] = chosen_engine
        result["language"] = self.detect_language(result["text"])
        result["ocr_quality_score"] = self.estimate_ocr_quality(result["text"])

        # Native tables as final fallback if live tables not present.
        if not result["tables"]:
            result["tables"] = self._extract_tables_native(file_path)

        return result

    def extract_financial_data(self, text: str) -> Dict[str, Any]:
        content = text or ""
        lowered = content.lower()
        patterns = {
            "revenue": r"(?:revenue|turnover|sales)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "net_profit": r"(?:net profit|profit after tax|pat)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "ebitda": r"ebitda\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "total_debt": r"(?:total debt|borrowings)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "net_worth": r"(?:net worth|shareholders'? equity)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "current_assets": r"(?:current assets)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "current_liabilities": r"(?:current liabilities)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "inventory": r"(?:inventory|stock in trade)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "receivables": r"(?:trade receivables|debtors)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "payables": r"(?:trade payables|creditors)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "cash": r"(?:cash and cash equivalents|cash)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "total_assets": r"(?:total assets)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "fixed_assets": r"(?:property plant and equipment|fixed assets)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "interest_expense": r"(?:finance cost|interest expense)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "depreciation": r"(?:depreciation(?: and amortization)?)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "cogs": r"(?:cost of goods sold|cost of materials consumed)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "operating_expense": r"(?:operating expenses?)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "cash_flow_operations": r"(?:cash flow from operations?)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "cash_flow_investing": r"(?:cash flow from investing)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "cash_flow_financing": r"(?:cash flow from financing)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "capex": r"(?:capital expenditure|capex)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "tax_expense": r"(?:tax expense|income tax)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "retained_earnings": r"(?:retained earnings)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "working_capital": r"(?:working capital)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "market_value_equity": r"(?:market capitalization|market value of equity)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "dscr": r"dscr\s*[:\-]?\s*([0-9,\.]+)",
            "interest_coverage": r"(?:interest coverage|icr)\s*[:\-]?\s*([0-9,\.]+)",
            "debt_equity_ratio": r"(?:debt\s*[:/\-]?\s*equity(?: ratio)?)\s*[:\-]?\s*([0-9,\.]+)",
        }

        extracted: Dict[str, Any] = {}
        for key, pattern in patterns.items():
            match = re.search(pattern, lowered, re.IGNORECASE)
            if not match:
                continue
            value = self._normalize_number(match.group(1))
            if value is not None:
                extracted[key] = value
        return extracted

    def extract_gst_data(self, text: str) -> Dict[str, Any]:
        content = text or ""
        gst_data: Dict[str, Any] = {}

        gstin_pattern = r"\d{2}[A-Z]{5}\d{4}[A-Z][A-Z\d]Z[A-Z\d]"
        gstin_match = re.search(gstin_pattern, content)
        if gstin_match:
            gst_data["gstin"] = gstin_match.group(0)

        patterns = {
            "gstr1": r"gstr[\s\-]?1\s*[:\-]?\s*([0-9,\.]+)",
            "gstr3b": r"gstr[\s\-]?3b\s*[:\-]?\s*([0-9,\.]+)",
            "gstr2a": r"gstr[\s\-]?2a\s*[:\-]?\s*([0-9,\.]+)",
            "gstr9": r"gstr[\s\-]?9\s*[:\-]?\s*([0-9,\.]+)",
            "itr_revenue": r"(?:itr[\s\-]?6.*revenue|schedule bp.*revenue)\s*[:\-]?\s*([0-9,\.]+)",
        }
        lowered = content.lower()
        for key, pattern in patterns.items():
            match = re.search(pattern, lowered, re.IGNORECASE)
            if match:
                value = self._normalize_number(match.group(1))
                if value is not None:
                    gst_data[key] = value
        return gst_data

    def extract_company_info(self, text: str) -> Dict[str, Any]:
        info: Dict[str, Any] = {}
        content = text or ""

        cin_pattern = r"[UL]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}"
        pan_pattern = r"[A-Z]{5}\d{4}[A-Z]"

        cin_match = re.search(cin_pattern, content)
        pan_match = re.search(pan_pattern, content)
        if cin_match:
            info["cin"] = cin_match.group(0)
        if pan_match:
            info["pan"] = pan_match.group(0)

        first_lines = [line.strip() for line in content.splitlines()[:25] if line.strip()]
        for line in first_lines:
            lowered = line.lower()
            if "private limited" in lowered or "pvt ltd" in lowered or "limited" in lowered:
                info["company_name"] = line
                break

        info["language"] = self.detect_language(content)
        return info

    def extract_cibil_data(self, text: str) -> Dict[str, Any]:
        snapshot = self.cibil_parser.parse(text or "")
        return snapshot.model_dump()

    def detect_language(self, text: str) -> str:
        content = (text or "").strip()
        if not content:
            return "unknown"

        if detect_language:
            try:
                return detect_language(content[:1000])
            except Exception:
                pass

        if re.search(r"[\u0900-\u097F]", content):
            return "hi"
        if re.search(r"[\u0A80-\u0AFF]", content):
            return "gu"
        if re.search(r"[\u0B80-\u0BFF]", content):
            return "ta"
        if re.search(r"[\u0C80-\u0CFF]", content):
            return "kn"
        return "en"

    def estimate_ocr_quality(self, text: str) -> float:
        content = (text or "").strip()
        if not content:
            return 0.0

        token_count = len(content.split())
        if token_count == 0:
            return 0.0

        noisy_tokens = len(re.findall(r"[^\w\s\.\,\-\:\/\(\)%₹]", content))
        noise_ratio = noisy_tokens / max(1, len(content))
        quality = max(0.0, min(1.0, 1.0 - (noise_ratio * 5.0)))
        if token_count < 100:
            quality *= 0.75
        return round(quality, 4)

    def _extract_native_text(self, file_path: str, result: Dict[str, Any]) -> str:
        text_content: List[str] = []
        try:
            with open(file_path, "rb") as file:
                reader = PyPDF2.PdfReader(file)
                result["page_count"] = len(reader.pages)
                result["metadata"] = reader.metadata or {}
                for page in reader.pages:
                    text_content.append(page.extract_text() or "")
        except Exception as exc:
            result["warnings"].append(f"Native PDF text extraction failed: {exc}")
        return "\n".join(text_content).strip()

    def _extract_tables_native(self, file_path: str) -> List[Any]:
        tables: List[Any] = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_tables = page.extract_tables() or []
                    tables.extend(page_tables)
        except Exception:
            pass
        return tables

    def _try_paddle_fallback(self, file_path: str, result: Dict[str, Any]) -> str:
        if not self.paddle.is_configured():
            result["warnings"].append("PaddleOCR fallback unavailable; install paddleocr and enable it.")
            return ""

        extracted_parts: List[str] = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    try:
                        image = page.to_image(resolution=250).original
                        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
                            image.save(temp_file.name, format="PNG")
                            extracted_parts.append(self.paddle.extract_from_image(temp_file.name))
                    except Exception as exc:
                        result["warnings"].append(f"PaddleOCR page fallback failed: {exc}")
            if extracted_parts:
                result["provider_trace"].append("paddleocr")
            return "\n".join(part for part in extracted_parts if part).strip()
        except Exception as exc:
            result["warnings"].append(f"PaddleOCR fallback failed: {exc}")
            return ""

    @staticmethod
    def _normalize_number(value: str) -> Optional[float]:
        cleaned = (value or "").replace(",", "").replace("₹", "").strip()
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
