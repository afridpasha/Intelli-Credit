import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from bank_statement_analytics import BankStatementAnalyticsEngine
from bank_statement_parser import BankStatementParser
from cibil_parser import CIBILParser
from document_parser import DocumentParser
from external_connectors import DatabricksRuntimeConnector, GSTLiveConnector, LiveConnectorError
from financial_statement_intelligence import FinancialStatementIntelligenceEngine
from gst_forensics import GSTForensicsEngine
from legal_document_scanner import LegalDocumentScanner
from models import (
    Agent1IngestionRequest,
    Agent1IngestionResponse,
    BankStatement,
    FinancialMetrics,
    GSTData,
    ParsedDocumentResult,
)
from site_visit_intelligence import SiteVisitIntelligenceEngine


class IngestorAgent:
    """
    Agent 1 orchestration:
    transforms all raw inputs into structured data and writes to Databricks Silver.
    """

    def __init__(self):
        self.document_parser = DocumentParser()
        self.bank_parser = BankStatementParser()
        self.gst_forensics = GSTForensicsEngine()
        self.bank_analytics = BankStatementAnalyticsEngine()
        self.financial_intelligence = FinancialStatementIntelligenceEngine()
        self.legal_scanner = LegalDocumentScanner()
        self.site_visit_engine = SiteVisitIntelligenceEngine()
        self.cibil_parser = CIBILParser()
        self.gst_live_connector = GSTLiveConnector()
        self.databricks_connector = DatabricksRuntimeConnector()

    def run(self, request: Agent1IngestionRequest) -> Agent1IngestionResponse:
        application_id = str(uuid.uuid4())
        warnings: List[str] = []

        parsed_documents, parsed_bundle = self._parse_uploaded_documents(request.uploaded_documents)

        gst_data = self._merge_gst_data(
            request_gst_data=request.gst_data,
            parsed_gst=parsed_bundle.get("gst", {}),
            request=request,
            warnings=warnings,
        )
        bank_statements = self._merge_bank_data(
            request_bank_data=request.bank_statements,
            parsed_documents=request.uploaded_documents,
            warnings=warnings,
        )
        financial_data, financial_raw_text = self._merge_financial_data(
            request_financial=request.financial_statements,
            parsed_financial=parsed_bundle.get("financial", {}),
            parsed_texts=parsed_bundle.get("texts", []),
        )

        cibil_snapshot = self._resolve_cibil_snapshot(request, parsed_bundle, warnings)
        site_visit_insight = self._resolve_site_visit_insight(request, financial_data, warnings)

        gst_flags = self.gst_forensics.analyze(
            gst_data=gst_data,
            bank_statements=bank_statements,
            financial_revenue=financial_data[-1].revenue if financial_data else 0.0,
        )
        bank_analytics = self.bank_analytics.analyze(bank_statements, gst_data)
        financial_intelligence = self.financial_intelligence.analyze(
            financial_data=financial_data,
            raw_text=financial_raw_text,
            supplemental_fields=parsed_bundle.get("financial", {}),
        )
        legal_intelligence = self.legal_scanner.scan(
            company_profile=request.company_profile,
            sanction_texts=parsed_bundle.get("texts", []),
            use_live_mca=request.use_live_mca,
            use_live_ecourts=request.use_live_ecourts,
        )

        silver_payload = {
            "application_id": application_id,
            "company_profile": request.company_profile.model_dump(),
            "parsed_documents": [item.model_dump() for item in parsed_documents],
            "gst_data": [item.model_dump() for item in gst_data],
            "bank_statements": [item.model_dump() for item in bank_statements],
            "financial_statements": [item.model_dump() for item in financial_data],
            "gst_forensics": [item.model_dump() for item in gst_flags],
            "bank_analytics": bank_analytics.model_dump(),
            "financial_intelligence": financial_intelligence.model_dump(),
            "legal_intelligence": legal_intelligence.model_dump(),
            "cibil_snapshot": cibil_snapshot.model_dump() if cibil_snapshot else None,
            "site_visit_insight": site_visit_insight.model_dump() if site_visit_insight else None,
            "generated_at": datetime.now().isoformat(),
        }

        silver_write_result: Dict[str, Any] = {"status": "skipped"}
        if request.persist_to_databricks:
            try:
                silver_write_result = self.databricks_connector.persist_silver_payload(
                    application_id=application_id,
                    payload=silver_payload,
                )
            except LiveConnectorError as exc:
                warnings.append(str(exc))
                silver_write_result = {"status": "failed", "reason": str(exc)}

        return Agent1IngestionResponse(
            application_id=application_id,
            company_name=request.company_profile.company_name,
            parsed_documents=parsed_documents,
            gst_forensics=gst_flags,
            bank_analytics=bank_analytics,
            financial_intelligence=financial_intelligence,
            legal_intelligence=legal_intelligence,
            cibil_snapshot=cibil_snapshot,
            site_visit_insight=site_visit_insight,
            silver_write_result=silver_write_result,
            warnings=warnings,
            generated_at=datetime.now(),
        )

    def _parse_uploaded_documents(
        self, uploaded_documents: List[str]
    ) -> tuple[List[ParsedDocumentResult], Dict[str, Any]]:
        results: List[ParsedDocumentResult] = []
        bundle: Dict[str, Any] = {"gst": {}, "financial": {}, "texts": []}

        for doc_path in uploaded_documents:
            path = Path(doc_path)
            if not path.exists():
                results.append(
                    ParsedDocumentResult(
                        file_name=path.name or doc_path,
                        warnings=[f"Document path not found: {doc_path}"],
                        extracted_fields={},
                    )
                )
                continue

            parsed = self.document_parser.parse_pdf(str(path), use_live_ocr=True)
            text = parsed.get("text", "")
            bundle["texts"].append(text)
            gst_fields = self.document_parser.extract_gst_data(text)
            fin_fields = self.document_parser.extract_financial_data(text)
            company_fields = self.document_parser.extract_company_info(text)
            cibil_fields = (
                self.document_parser.extract_cibil_data(text)
                if "cibil" in path.name.lower()
                else {}
            )

            bundle["gst"].update(gst_fields)
            bundle["financial"].update(fin_fields)
            if cibil_fields:
                bundle["cibil"] = cibil_fields

            extracted_fields = {
                "company": company_fields,
                "gst": gst_fields,
                "financial": fin_fields,
            }
            if cibil_fields:
                extracted_fields["cibil"] = cibil_fields

            results.append(
                ParsedDocumentResult(
                    file_name=path.name,
                    document_type="pdf",
                    language=parsed.get("language", "unknown"),
                    ocr_engine=parsed.get("ocr_engine", "native"),
                    ocr_quality_score=float(parsed.get("ocr_quality_score", 0.0)),
                    page_count=int(parsed.get("page_count", 0)),
                    extracted_text_chars=len(text),
                    extracted_fields=extracted_fields,
                    warnings=[str(item) for item in parsed.get("warnings", [])],
                )
            )

        return results, bundle

    def _merge_gst_data(
        self,
        request_gst_data: List[GSTData],
        parsed_gst: Dict[str, Any],
        request: Agent1IngestionRequest,
        warnings: List[str],
    ) -> List[GSTData]:
        gst_data = list(request_gst_data or [])

        if not gst_data and parsed_gst:
            gst_data = [
                GSTData(
                    gstr1_turnover=float(parsed_gst.get("gstr1", 0.0)),
                    gstr3b_turnover=float(parsed_gst.get("gstr3b", 0.0)),
                    gstr2a_purchases=float(parsed_gst.get("gstr2a", 0.0)),
                    gstr9_annual=float(parsed_gst.get("gstr9", 0.0)),
                    filing_period=request.gst_period_to or "UNKNOWN",
                    source="Parsed Document",
                    confidence_score=0.8,
                )
            ]

        if request.use_live_gst:
            try:
                live_payload = self.gst_live_connector.fetch_returns(
                    gstin=request.company_profile.gstin or "",
                    period_from=request.gst_period_from,
                    period_to=request.gst_period_to,
                )
                live_record = self._map_live_gst_payload(live_payload, request)
                if live_record:
                    gst_data = [live_record]
            except LiveConnectorError as exc:
                warnings.append(str(exc))

        return gst_data

    def _map_live_gst_payload(
        self, payload: Dict[str, Any], request: Agent1IngestionRequest
    ) -> Optional[GSTData]:
        data = payload.get("data") or payload
        gstr1 = self._to_float(data.get("gstr1_turnover") or data.get("gstr1_total_sales"))
        gstr3b = self._to_float(data.get("gstr3b_turnover") or data.get("gstr3b_total_sales"))
        gstr2a = self._to_float(data.get("gstr2a_purchases") or data.get("gstr2a_total_itc"))
        gstr9 = self._to_float(data.get("gstr9_annual") or data.get("gstr9_turnover"))
        if gstr1 is None and gstr3b is None:
            return None
        return GSTData(
            gstr1_turnover=gstr1 or 0.0,
            gstr3b_turnover=gstr3b or 0.0,
            gstr2a_purchases=gstr2a or 0.0,
            gstr9_annual=gstr9 or 0.0,
            filing_period=request.gst_period_to or data.get("filing_period") or "LIVE",
            source="GST Live API",
            confidence_score=0.98,
        )

    def _merge_bank_data(
        self,
        request_bank_data: List[BankStatement],
        parsed_documents: List[str],
        warnings: List[str],
    ) -> List[BankStatement]:
        if request_bank_data:
            return request_bank_data

        parsed_bank_statements: List[BankStatement] = []
        for doc in parsed_documents:
            if "bank" not in Path(doc).name.lower():
                continue
            try:
                summary = self.bank_parser.parse(doc)
                parsed_bank_statements.append(
                    BankStatement(
                        total_receipts=summary.get("total_receipts", 0.0),
                        total_payments=summary.get("total_payments", 0.0),
                        average_balance=summary.get("average_balance", 0.0),
                        month_end_balance=summary.get("month_end_balance", 0.0),
                        total_cheques_issued=summary.get("total_cheques_issued", 0),
                        cheque_returns=summary.get("cheque_returns", 0),
                        round_cash_withdrawals=summary.get("round_cash_withdrawals", 0.0),
                        salary_credits_count=summary.get("salary_credits_count", 0),
                        emi_bounce_count=summary.get("emi_bounce_count", 0),
                        nach_mandate_count=summary.get("nach_mandate_count", 0),
                        transaction_count=summary.get("transaction_count", 0),
                        opening_balance=summary.get("opening_balance", 0.0),
                        closing_balance=summary.get("closing_balance", 0.0),
                        period="PARSED",
                        source=f"Bank Statement Parser ({summary.get('bank_name', 'UNKNOWN')})",
                        confidence_score=0.9,
                    )
                )
            except Exception as exc:
                warnings.append(f"Bank statement parsing failed for {doc}: {exc}")
        return parsed_bank_statements

    def _merge_financial_data(
        self,
        request_financial: List[FinancialMetrics],
        parsed_financial: Dict[str, Any],
        parsed_texts: List[str],
    ) -> tuple[List[FinancialMetrics], str]:
        if request_financial:
            return request_financial, "\n".join(parsed_texts)

        if not parsed_financial:
            return [], "\n".join(parsed_texts)

        financial = FinancialMetrics(
            revenue=float(parsed_financial.get("revenue", 0.0)),
            ebitda=float(parsed_financial.get("ebitda", 0.0)),
            net_profit=float(parsed_financial.get("net_profit", 0.0)),
            total_debt=float(parsed_financial.get("total_debt", parsed_financial.get("debt", 0.0))),
            net_worth=float(parsed_financial.get("net_worth", 0.0)),
            current_ratio=float(parsed_financial.get("current_ratio", 0.0)),
            debt_equity_ratio=float(parsed_financial.get("debt_equity_ratio", 0.0)),
            dscr=float(parsed_financial.get("dscr", 0.0)),
            interest_coverage=float(parsed_financial.get("interest_coverage", 0.0)),
            year="PARSED",
            confidence_score=0.85,
            source="Parsed Financial Document",
        )
        return [financial], "\n".join(parsed_texts)

    def _resolve_cibil_snapshot(
        self,
        request: Agent1IngestionRequest,
        parsed_bundle: Dict[str, Any],
        warnings: List[str],
    ):
        if request.use_live_cibil:
            try:
                return self.cibil_parser.fetch_live_snapshot(
                    company_name=request.company_profile.company_name,
                    pan=request.company_profile.pan,
                )
            except LiveConnectorError as exc:
                warnings.append(str(exc))

        if request.cibil_report_text:
            return self.cibil_parser.parse(request.cibil_report_text)

        if "cibil" in parsed_bundle:
            raw = parsed_bundle["cibil"]
            return self.cibil_parser.parse(str(raw))

        return None

    def _resolve_site_visit_insight(
        self,
        request: Agent1IngestionRequest,
        financial_data: List[FinancialMetrics],
        warnings: List[str],
    ):
        # If an audio file path is passed in site_visit_voice_note and exists, treat as live audio.
        maybe_audio_path = request.site_visit_voice_note or ""
        if maybe_audio_path and os.path.exists(maybe_audio_path):
            try:
                return self.site_visit_engine.analyze_multimodal(
                    audio_file_path=maybe_audio_path,
                    image_file_path=request.site_visit_photo_path,
                    financial_data=financial_data,
                    site_visit=request.site_visit,
                )
            except Exception as exc:
                warnings.append(f"Multimodal site-visit processing failed: {exc}")

        return self.site_visit_engine.analyze(
            voice_note=request.site_visit_voice_note,
            site_visit=request.site_visit,
            financial_data=financial_data,
        )

    @staticmethod
    def _to_float(value: Any) -> Optional[float]:
        if value is None:
            return None
        try:
            return float(str(value).replace(",", "").strip())
        except Exception:
            return None
