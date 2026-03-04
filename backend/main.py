import os
import time
import uuid
import sys
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

CURRENT_DIR = os.path.dirname(__file__)
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from bank_statement_analytics import BankStatementAnalyticsEngine
from cibil_parser import CIBILParser
from confidence_engine import ConfidenceEngine
from document_parser import DocumentParser
from gst_forensics import GSTForensicsEngine
from ml_scorer import MLScoringEngine
from models import (
    BankAnalyticsResult,
    BankStatement,
    CompanyProfile,
    CreditAppraisalRequest,
    CreditAppraisalResponse,
    FinancialMetrics,
    GSTData,
    RegulatoryAssessment,
    ResearchFinding,
    SiteVisitObservation,
)
from recommendation_engine import RecommendationEngine
from regulatory_intelligence import RegulatoryIntelligenceEngine
from research_agent import ResearchAgent
from site_visit_intelligence import SiteVisitIntelligenceEngine

app = FastAPI(title="Intelli-Credit API", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

gst_forensics = GSTForensicsEngine()
bank_analytics_engine = BankStatementAnalyticsEngine()
research_agent = ResearchAgent()
regulatory_engine = RegulatoryIntelligenceEngine()
recommendation_engine = RecommendationEngine()
document_parser = DocumentParser()
site_visit_engine = SiteVisitIntelligenceEngine()
cibil_parser = CIBILParser()
confidence_engine = ConfidenceEngine()
ml_scoring_engine = MLScoringEngine()


class RegulatoryCheckRequest(BaseModel):
    company_profile: CompanyProfile
    financial_statements: List[FinancialMetrics] = Field(default_factory=list)
    research_findings: List[ResearchFinding] = Field(default_factory=list)


class SiteVisitInsightRequest(BaseModel):
    voice_note: Optional[str] = None
    site_visit: Optional[SiteVisitObservation] = None
    financial_statements: List[FinancialMetrics] = Field(default_factory=list)


@app.get("/")
def read_root():
    return {
        "message": "Intelli-Credit API",
        "version": "3.0.0",
        "status": "operational",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/api/appraisal", response_model=CreditAppraisalResponse)
async def create_credit_appraisal(request: CreditAppraisalRequest):
    """
    Full appraisal orchestration:
    GST forensics + bank intelligence + research + regulatory + ML + recommendation.
    """
    start_time = time.time()
    request_id = str(uuid.uuid4())

    try:
        financial_data = request.financial_statements or []
        gst_data = request.gst_data or []
        bank_data = request.bank_statements or []

        # Step 1: Core intelligence signals.
        gst_flags = gst_forensics.analyze(
            gst_data=gst_data,
            bank_statements=bank_data,
            financial_revenue=financial_data[-1].revenue if financial_data else 0.0,
        )
        bank_analytics = bank_analytics_engine.analyze(
            bank_statements=bank_data,
            gst_data=gst_data,
        )
        research_findings = research_agent.research_company(
            company_name=request.company_profile.company_name,
            promoter_name=request.company_profile.promoter_name,
            sector=request.company_profile.sector,
            include_regulatory=True,
        )
        regulatory_assessment = regulatory_engine.assess(
            company_profile=request.company_profile,
            financial_data=financial_data,
            research_findings=research_findings,
        )

        # Step 2: CIBIL + site-visit intelligence.
        cibil_snapshot = (
            cibil_parser.parse(request.cibil_report_text)
            if request.cibil_report_text
            else None
        )
        site_visit_insight = site_visit_engine.analyze(
            voice_note=request.site_visit_voice_note,
            site_visit=request.site_visit,
            financial_data=financial_data,
        )

        # Step 3: ML surrogate scoring and recommendation.
        ml_scoring = ml_scoring_engine.score(
            financial_data=financial_data,
            gst_flags=gst_flags,
            bank_analytics=bank_analytics,
            research_findings=research_findings,
            regulatory_assessment=regulatory_assessment,
            cibil_snapshot=cibil_snapshot,
            site_visit_insight=site_visit_insight,
        )
        five_cs_score, recommendation = recommendation_engine.generate_recommendation(
            financial_data=financial_data,
            gst_flags=gst_flags,
            research_findings=research_findings,
            site_visit=request.site_visit,
            requested_amount=request.company_profile.requested_loan_amount,
            bank_analytics=bank_analytics,
            ml_scoring=ml_scoring,
            regulatory_assessment=regulatory_assessment,
            cibil_snapshot=cibil_snapshot,
            site_visit_insight=site_visit_insight,
        )

        # Step 4: Confidence weighting across all source streams.
        source_confidence = confidence_engine.assess(
            request=request,
            research_findings=research_findings,
            cibil_snapshot=cibil_snapshot,
        )
        confidence_score = confidence_engine.aggregate(source_confidence)
        processing_time = time.time() - start_time

        data_sources_used = [
            "GST Data",
            "Bank Statements",
            "Financial Statements",
            "Web Research",
            "Regulatory Intelligence",
            "Site Visit Observations",
        ]
        if cibil_snapshot:
            data_sources_used.append("CIBIL Commercial")

        return CreditAppraisalResponse(
            request_id=request_id,
            company_name=request.company_profile.company_name,
            timestamp=datetime.now(),
            gst_forensics=gst_flags,
            bank_analytics=bank_analytics,
            research_findings=research_findings,
            regulatory_assessment=regulatory_assessment,
            cibil_snapshot=cibil_snapshot,
            site_visit_insight=site_visit_insight,
            ml_scoring=ml_scoring,
            five_cs_score=five_cs_score,
            recommendation=recommendation,
            source_confidence=source_confidence,
            processing_time=processing_time,
            data_sources_used=data_sources_used,
            confidence_score=round(confidence_score, 4),
        )

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/upload/document")
async def upload_document(file: UploadFile = File(...)):
    """Upload and parse documents with extraction metadata."""
    try:
        os.makedirs("./data/uploads", exist_ok=True)
        file_path = f"./data/uploads/{file.filename}"
        with open(file_path, "wb") as output:
            content = await file.read()
            output.write(content)

        if not file.filename.lower().endswith(".pdf"):
            return {"filename": file.filename, "status": "unsupported_format"}

        parsed_data = document_parser.parse_pdf(file_path)
        text = parsed_data.get("text", "")
        financial_data = document_parser.extract_financial_data(text)
        gst_data = document_parser.extract_gst_data(text)
        company_info = document_parser.extract_company_info(text)

        response_payload = {
            "filename": file.filename,
            "status": "success",
            "extracted_data": {
                "financial": financial_data,
                "gst": gst_data,
                "company": company_info,
            },
            "document_intelligence": {
                "language": parsed_data.get("language", "unknown"),
                "ocr_quality_score": parsed_data.get("ocr_quality_score", 0.0),
                "page_count": parsed_data.get("page_count", 0),
            },
        }

        if "cibil" in file.filename.lower():
            response_payload["extracted_data"]["cibil"] = document_parser.extract_cibil_data(text)

        return response_payload

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/gst/forensics")
async def analyze_gst(gst_data: List[GSTData], bank_statements: List[BankStatement]):
    """Standalone GST forensics endpoint."""
    try:
        flags = gst_forensics.analyze(gst_data, bank_statements)
        summary = gst_forensics.generate_summary(flags)
        return {"flags": flags, "summary": summary}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/research")
async def research_company(
    company_name: str,
    promoter_name: Optional[str] = None,
    sector: Optional[str] = None,
):
    """Standalone research endpoint."""
    try:
        findings = research_agent.research_company(company_name, promoter_name, sector)
        timeline = research_agent.generate_sentiment_timeline(findings)
        return {
            "findings": findings,
            "timeline": timeline,
            "summary": {
                "total_findings": len(findings),
                "negative_count": len([item for item in findings if item.sentiment == "negative"]),
                "positive_count": len([item for item in findings if item.sentiment == "positive"]),
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/bank/analytics", response_model=BankAnalyticsResult)
async def analyze_bank_statements(
    bank_statements: List[BankStatement],
    gst_data: Optional[List[GSTData]] = None,
):
    """Standalone deep bank statement analytics."""
    try:
        return bank_analytics_engine.analyze(bank_statements=bank_statements, gst_data=gst_data or [])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/regulatory/check", response_model=RegulatoryAssessment)
async def regulatory_check(request: RegulatoryCheckRequest):
    """Standalone regulatory compliance check."""
    try:
        return regulatory_engine.assess(
            company_profile=request.company_profile,
            financial_data=request.financial_statements,
            research_findings=request.research_findings,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/site-visit/insight")
async def analyze_site_visit(request: SiteVisitInsightRequest):
    """Voice/text to structured site-visit insight."""
    try:
        return site_visit_engine.analyze(
            voice_note=request.voice_note,
            site_visit=request.site_visit,
            financial_data=request.financial_statements,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
