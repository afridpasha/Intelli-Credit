from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class DecisionType(str, Enum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    CONDITIONAL = "CONDITIONAL"

class GSTData(BaseModel):
    """GST Filing Data"""
    gstr1_turnover: float = 0.0
    gstr3b_turnover: float = 0.0
    gstr2a_purchases: float = 0.0
    gstr9_annual: float = 0.0
    filing_period: str
    confidence_score: float = 1.0

class BankStatement(BaseModel):
    """Bank Statement Data"""
    total_receipts: float = 0.0
    total_payments: float = 0.0
    average_balance: float = 0.0
    period: str
    confidence_score: float = 1.0

class FinancialMetrics(BaseModel):
    """Financial Statement Metrics"""
    revenue: float = 0.0
    ebitda: float = 0.0
    net_profit: float = 0.0
    total_debt: float = 0.0
    net_worth: float = 0.0
    current_ratio: float = 0.0
    debt_equity_ratio: float = 0.0
    dscr: float = 0.0
    interest_coverage: float = 0.0
    year: str
    confidence_score: float = 1.0

class GSTForensicFlag(BaseModel):
    """GST Forensic Analysis Flag"""
    flag_type: str
    severity: RiskLevel
    description: str
    evidence: str
    impact: str
    source: str

class ResearchFinding(BaseModel):
    """Research Agent Finding"""
    category: str  # promoter, company, sector, legal
    title: str
    description: str
    sentiment: str  # positive, negative, neutral
    source: str
    url: Optional[str] = None
    date: Optional[str] = None
    confidence_score: float = 1.0

class SiteVisitObservation(BaseModel):
    """Primary Site Visit Data"""
    capacity_utilization: float = 0.0
    equipment_condition: str = "Good"
    workforce_morale: str = "Good"
    inventory_quality: str = "Good"
    environmental_compliance: str = "Compliant"
    safety_standards: str = "Adequate"
    free_form_notes: str = ""

class FiveCsScore(BaseModel):
    """Five Cs Credit Assessment"""
    character_score: float = 0.0
    character_details: Dict[str, Any] = {}
    
    capacity_score: float = 0.0
    capacity_details: Dict[str, Any] = {}
    
    capital_score: float = 0.0
    capital_details: Dict[str, Any] = {}
    
    collateral_score: float = 0.0
    collateral_details: Dict[str, Any] = {}
    
    conditions_score: float = 0.0
    conditions_details: Dict[str, Any] = {}
    
    overall_score: float = 0.0

class ReasoningStep(BaseModel):
    """Individual reasoning step with evidence"""
    step: str
    explanation: str
    evidence: str
    source: str
    impact: str

class CreditRecommendation(BaseModel):
    """Final Credit Recommendation"""
    decision: DecisionType
    recommended_amount: float
    requested_amount: float
    interest_rate: float
    base_rate: float
    risk_premium: float
    reasoning_chain: List[ReasoningStep]
    key_conditions: List[str]
    top_risks: List[str]
    top_strengths: List[str]
    confidence_score: float

class CompanyProfile(BaseModel):
    """Company Information"""
    company_name: str
    cin: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    sector: str = "Unknown"
    incorporation_date: Optional[str] = None
    promoter_name: str = "Unknown"
    requested_loan_amount: float = 0.0

class CreditAppraisalRequest(BaseModel):
    """Complete Credit Appraisal Request"""
    company_profile: CompanyProfile
    gst_data: Optional[List[GSTData]] = []
    bank_statements: Optional[List[BankStatement]] = []
    financial_statements: Optional[List[FinancialMetrics]] = []
    site_visit: Optional[SiteVisitObservation] = None
    uploaded_documents: List[str] = []

class CreditAppraisalResponse(BaseModel):
    """Complete Credit Appraisal Response"""
    request_id: str
    company_name: str
    timestamp: datetime
    
    # Analysis Results
    gst_forensics: List[GSTForensicFlag]
    research_findings: List[ResearchFinding]
    five_cs_score: FiveCsScore
    
    # Final Recommendation
    recommendation: CreditRecommendation
    
    # Audit Trail
    processing_time: float
    data_sources_used: List[str]
    confidence_score: float
