import re
from typing import Any, Dict, List, Optional

import PyPDF2
import pdfplumber

from cibil_parser import CIBILParser

try:
    from langdetect import detect as detect_language
except Exception:  # pragma: no cover - optional dependency
    detect_language = None


class DocumentParser:
    """
    Universal parser for financial credit documents.
    Includes language detection, OCR-quality heuristics, and domain extraction.
    """

    def __init__(self):
        self.supported_formats = [".pdf", ".docx"]
        self.cibil_parser = CIBILParser()

    def parse_pdf(self, file_path: str) -> Dict[str, Any]:
        result = {
            "text": "",
            "tables": [],
            "metadata": {},
            "page_count": 0,
            "language": "unknown",
            "ocr_quality_score": 0.0,
        }

        try:
            with open(file_path, "rb") as file:
                reader = PyPDF2.PdfReader(file)
                result["page_count"] = len(reader.pages)
                result["metadata"] = reader.metadata or {}
                text_content = []
                for page in reader.pages:
                    text_content.append(page.extract_text() or "")
                result["text"] = "\n".join(text_content)

            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    tables = page.extract_tables() or []
                    if tables:
                        result["tables"].extend(tables)

            result["language"] = self.detect_language(result["text"])
            result["ocr_quality_score"] = self.estimate_ocr_quality(result["text"])
        except Exception as exc:
            result["error"] = str(exc)

        return result

    def extract_financial_data(self, text: str) -> Dict[str, Any]:
        financial_data: Dict[str, Any] = {}
        patterns = {
            "revenue": r"(?:revenue|turnover|sales)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "profit": r"(?:net profit|profit after tax|pat)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "ebitda": r"ebitda\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "debt": r"(?:total debt|borrowings)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "net_worth": r"(?:net worth|shareholders'? equity)\s*[:\-]?\s*([0-9,\.]+)\s*(?:cr|crore|lakh)?",
            "dscr": r"dscr\s*[:\-]?\s*([0-9,\.]+)",
            "interest_coverage": r"(?:interest coverage|icr)\s*[:\-]?\s*([0-9,\.]+)",
        }

        lowered = text.lower() if text else ""
        for key, pattern in patterns.items():
            match = re.search(pattern, lowered, re.IGNORECASE)
            if not match:
                continue
            value = self._normalize_number(match.group(1))
            if value is not None:
                financial_data[key] = value

        return financial_data

    def extract_gst_data(self, text: str) -> Dict[str, Any]:
        gst_data: Dict[str, Any] = {}
        gstin_pattern = r"\d{2}[A-Z]{5}\d{4}[A-Z][A-Z\d]Z[A-Z\d]"
        gstin_match = re.search(gstin_pattern, text or "")
        if gstin_match:
            gst_data["gstin"] = gstin_match.group(0)

        patterns = {
            "gstr1": r"gstr[\s\-]?1\s*[:\-]?\s*([0-9,\.]+)",
            "gstr3b": r"gstr[\s\-]?3b\s*[:\-]?\s*([0-9,\.]+)",
            "gstr2a": r"gstr[\s\-]?2a\s*[:\-]?\s*([0-9,\.]+)",
            "gstr9": r"gstr[\s\-]?9\s*[:\-]?\s*([0-9,\.]+)",
        }
        lowered = text.lower() if text else ""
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

        first_lines = [line.strip() for line in content.splitlines()[:20] if line.strip()]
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

    def parse_bank_statement(self, file_path: str) -> Dict[str, Any]:
        parsed = self.parse_pdf(file_path)
        bank_data = {
            "total_receipts": 0.0,
            "total_payments": 0.0,
            "average_balance": 0.0,
            "month_end_balance": 0.0,
            "transactions": [],
            "total_cheques_issued": 0,
            "cheque_returns": 0,
            "salary_credits_count": 0,
            "emi_bounce_count": 0,
            "round_cash_withdrawals": 0.0,
        }

        for table in parsed.get("tables", []):
            for row in table:
                if not row:
                    continue
                row_text = " ".join(str(cell) for cell in row if cell).lower()
                debit = self._extract_first_number(row[2]) if len(row) > 2 else None
                credit = self._extract_first_number(row[3]) if len(row) > 3 else None
                balance = self._extract_first_number(row[4]) if len(row) > 4 else None

                if debit is not None:
                    bank_data["total_payments"] += debit
                if credit is not None:
                    bank_data["total_receipts"] += credit
                if balance is not None:
                    bank_data["transactions"].append(balance)

                if "cheque return" in row_text or "chq return" in row_text:
                    bank_data["cheque_returns"] += 1
                if "salary" in row_text:
                    bank_data["salary_credits_count"] += 1
                if "emi" in row_text and ("return" in row_text or "bounce" in row_text):
                    bank_data["emi_bounce_count"] += 1
                if "cash" in row_text and debit and float(int(debit)) == float(debit):
                    bank_data["round_cash_withdrawals"] += debit

        balances = bank_data["transactions"]
        if balances:
            bank_data["average_balance"] = sum(balances) / len(balances)
            bank_data["month_end_balance"] = max(balances[-3:]) if len(balances) >= 3 else balances[-1]

        return bank_data

    def detect_language(self, text: str) -> str:
        content = (text or "").strip()
        if not content:
            return "unknown"

        if detect_language:
            try:
                return detect_language(content[:1000])
            except Exception:
                pass

        # Basic fallback for Indic scripts.
        if re.search(r"[\u0900-\u097F]", content):
            return "hi"
        if re.search(r"[\u0A80-\u0AFF]", content):
            return "gu"
        if re.search(r"[\u0B80-\u0BFF]", content):
            return "ta"
        return "en"

    def estimate_ocr_quality(self, text: str) -> float:
        content = (text or "").strip()
        if not content:
            return 0.0

        token_count = len(content.split())
        if token_count == 0:
            return 0.0

        noisy_tokens = len(re.findall(r"[^\w\s\.\,\-\:\/\(\)]", content))
        noise_ratio = noisy_tokens / max(1, len(content))
        quality = max(0.0, min(1.0, 1.0 - (noise_ratio * 5.0)))

        # Penalize extremely short outputs from long documents.
        if token_count < 80:
            quality *= 0.7

        return round(quality, 4)

    @staticmethod
    def _normalize_number(value: str) -> Optional[float]:
        cleaned = (value or "").replace(",", "").strip()
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None

    @staticmethod
    def _extract_first_number(value: Any) -> Optional[float]:
        if value is None:
            return None
        text = str(value)
        match = re.search(r"(\d+(?:,\d{3})*(?:\.\d+)?)", text)
        if not match:
            return None
        cleaned = match.group(1).replace(",", "")
        try:
            return float(cleaned)
        except ValueError:
            return None
