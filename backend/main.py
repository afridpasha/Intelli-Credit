import os
import time
import uuid
import sys
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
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
from ingestor_agent import IngestorAgent
from ml_scorer import MLScoringEngine
from models import (
    Agent2ResearchState,
    Agent1IngestionRequest,
    Agent1IngestionResponse,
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
ingestor_agent = IngestorAgent()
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


class Agent2ResearchRequest(BaseModel):
    company_name: str
    promoter_name: Optional[str] = None
    sector: Optional[str] = None
    nic_code: Optional[str] = None
    listed_entity: bool = False
    include_regulatory: bool = True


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


@app.post("/api/agent1/ingest", response_model=Agent1IngestionResponse)
async def run_agent1_ingestion(request: Agent1IngestionRequest):
    """
    Agent 1 complete ingestion pipeline:
    document parsing, GST forensics, bank intelligence, financial intelligence,
    legal scanner, CIBIL integration, site-visit ingestion, and Databricks Silver persistence.
    """
    try:
        return ingestor_agent.run(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/agent1/site-visit/multimodal")
async def process_site_visit_multimodal(
    audio_file: UploadFile = File(...),
    image_file: Optional[UploadFile] = File(None),
    notes: str = Form(""),
):
    """
    Live multimodal processing endpoint:
    audio -> Whisper transcription, image -> GPT-4o vision, structured extraction.
    """
    try:
        os.makedirs("./data/uploads", exist_ok=True)
        audio_path = os.path.join("./data/uploads", f"audio_{uuid.uuid4().hex}_{audio_file.filename}")
        with open(audio_path, "wb") as output:
            output.write(await audio_file.read())

        image_path = None
        if image_file:
            image_path = os.path.join("./data/uploads", f"img_{uuid.uuid4().hex}_{image_file.filename}")
            with open(image_path, "wb") as output:
                output.write(await image_file.read())

        insight = site_visit_engine.analyze_multimodal(
            audio_file_path=audio_path,
            image_file_path=image_path,
            financial_data=[],
            site_visit=None,
            additional_notes=notes,
        )
        return {
            "status": "success",
            "insight": insight,
            "audio_file": audio_file.filename,
            "image_file": image_file.filename if image_file else None,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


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
        agent2_research = research_agent.run_agent2(
            company_name=request.company_profile.company_name,
            promoter_name=request.company_profile.promoter_name,
            sector=request.company_profile.sector,
            nic_code=request.company_profile.nic_code,
            listed_entity=request.company_profile.listed_entity,
            include_regulatory=True,
        )
        research_findings = agent2_research.findings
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
            agent2_research=agent2_research,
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
                "ocr_engine": parsed_data.get("ocr_engine", "native"),
                "provider_trace": parsed_data.get("provider_trace", []),
                "warnings": parsed_data.get("warnings", []),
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
    nic_code: Optional[str] = None,
    listed_entity: bool = False,
    include_regulatory: bool = True,
):
    """Standalone research endpoint."""
    try:
        state = research_agent.run_agent2(
            company_name=company_name,
            promoter_name=promoter_name,
            sector=sector,
            nic_code=nic_code,
            listed_entity=listed_entity,
            include_regulatory=include_regulatory,
        )
        findings = state.findings
        timeline = research_agent.generate_sentiment_timeline(findings)
        return {
            "agent2_research": state,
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


@app.post("/api/agent2/research", response_model=Agent2ResearchState)
async def run_agent2_research(request: Agent2ResearchRequest):
    """Dedicated Agent 2 endpoint returning structured shared-state output."""
    try:
        return research_agent.run_agent2(
            company_name=request.company_name,
            promoter_name=request.promoter_name,
            sector=request.sector,
            nic_code=request.nic_code,
            listed_entity=request.listed_entity,
            include_regulatory=request.include_regulatory,
        )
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
    import threading
    import time
    import webbrowser
    from pathlib import Path
    
    def start_flask():
        """Start Flask frontend in background thread"""
        # Add parent directory to path
        project_root = Path(__file__).parent.parent
        
        # Change working directory to Flask app directory
        flask_dir = project_root / "frontend"
        os.chdir(flask_dir)
        
        # Import and run Flask app
        import importlib.util
        spec = importlib.util.spec_from_file_location("flask_app", project_root / "frontend" / "app.py")
        flask_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(flask_module)
        flask_module.app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
    
    print("=" * 60)
    print("🏦 INTELLI-CREDIT - AI-Powered Credit Appraisal")
    print("=" * 60)
    print("🚀 Starting FastAPI Backend on http://localhost:8000...")
    print("🎨 Starting Flask Frontend on http://localhost:5000...")
    print("=" * 60)
    print()
    
    # Start Flask in background thread
    flask_thread = threading.Thread(target=start_flask, daemon=True)
    flask_thread.start()
    
    # Wait for Flask to initialize
    time.sleep(2)
    
    print("✅ Flask UI started successfully!")
    print("✅ Starting FastAPI Backend...")
    print("\n📱 Access the application at: http://localhost:5000")
    print("📡 API Documentation at: http://localhost:8000/docs")
    print("\nPress CTRL+C to stop both servers\n")
    
    # Open browser automatically
    try:
        webbrowser.open('http://localhost:5000')
    except:
        pass
    
    # Start FastAPI (blocking)
    uvicorn.run(app, host="0.0.0.0", port=8000)
