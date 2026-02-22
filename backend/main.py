from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import uuid
from datetime import datetime
import time

from models import (
    CreditAppraisalRequest, CreditAppraisalResponse,
    CompanyProfile, GSTData, BankStatement, FinancialMetrics,
    SiteVisitObservation
)
from gst_forensics import GSTForensicsEngine
from research_agent import ResearchAgent
from recommendation_engine import RecommendationEngine
from document_parser import DocumentParser

app = FastAPI(title="Intelli-Credit API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize engines
gst_forensics = GSTForensicsEngine()
research_agent = ResearchAgent()
recommendation_engine = RecommendationEngine()
document_parser = DocumentParser()

@app.get("/")
def read_root():
    return {
        "message": "Intelli-Credit API",
        "version": "1.0.0",
        "status": "operational"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/api/appraisal", response_model=CreditAppraisalResponse)
async def create_credit_appraisal(request: CreditAppraisalRequest):
    """
    Main endpoint for credit appraisal
    Orchestrates all analysis engines
    """
    start_time = time.time()
    request_id = str(uuid.uuid4())
    
    try:
        # Step 1: GST Forensics Analysis
        gst_flags = gst_forensics.analyze(
            gst_data=request.gst_data or [],
            bank_statements=request.bank_statements or [],
            financial_revenue=request.financial_statements[-1].revenue if request.financial_statements else 0.0
        )
        
        # Step 2: Research Agent
        research_findings = research_agent.research_company(
            company_name=request.company_profile.company_name,
            promoter_name=request.company_profile.promoter_name,
            sector=request.company_profile.sector
        )
        
        # Step 3: Five Cs Scoring & Recommendation
        five_cs_score, recommendation = recommendation_engine.generate_recommendation(
            financial_data=request.financial_statements or [],
            gst_flags=gst_flags,
            research_findings=research_findings,
            site_visit=request.site_visit,
            requested_amount=request.company_profile.requested_loan_amount
        )
        
        # Calculate processing time
        processing_time = time.time() - start_time
        
        # Build response
        response = CreditAppraisalResponse(
            request_id=request_id,
            company_name=request.company_profile.company_name,
            timestamp=datetime.now(),
            gst_forensics=gst_flags,
            research_findings=research_findings,
            five_cs_score=five_cs_score,
            recommendation=recommendation,
            processing_time=processing_time,
            data_sources_used=[
                "GST Data", "Bank Statements", "Financial Statements",
                "Web Research", "Site Visit Observations"
            ],
            confidence_score=recommendation.confidence_score
        )
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/upload/document")
async def upload_document(file: UploadFile = File(...)):
    """Upload and parse financial documents"""
    try:
        # Save file temporarily
        file_path = f"./data/uploads/{file.filename}"
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Parse document
        if file.filename.endswith('.pdf'):
            parsed_data = document_parser.parse_pdf(file_path)
            
            # Extract structured data
            financial_data = document_parser.extract_financial_data(parsed_data['text'])
            gst_data = document_parser.extract_gst_data(parsed_data['text'])
            company_info = document_parser.extract_company_info(parsed_data['text'])
            
            return {
                "filename": file.filename,
                "status": "success",
                "extracted_data": {
                    "financial": financial_data,
                    "gst": gst_data,
                    "company": company_info
                }
            }
        else:
            return {"filename": file.filename, "status": "unsupported_format"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/gst/forensics")
async def analyze_gst(gst_data: List[GSTData], bank_statements: List[BankStatement]):
    """Standalone GST forensics analysis"""
    try:
        flags = gst_forensics.analyze(gst_data, bank_statements)
        summary = gst_forensics.generate_summary(flags)
        
        return {
            "flags": flags,
            "summary": summary
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/research")
async def research_company(company_name: str, promoter_name: str = None, sector: str = None):
    """Standalone research agent"""
    try:
        findings = research_agent.research_company(company_name, promoter_name, sector)
        timeline = research_agent.generate_sentiment_timeline(findings)
        
        return {
            "findings": findings,
            "timeline": timeline,
            "summary": {
                "total_findings": len(findings),
                "negative_count": len([f for f in findings if f.sentiment == 'negative']),
                "positive_count": len([f for f in findings if f.sentiment == 'positive'])
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
