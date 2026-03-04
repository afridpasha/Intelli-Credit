from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DecisionType(str, Enum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    CONDITIONAL = "CONDITIONAL"


class ConfidenceLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class GSTData(BaseModel):
    """GST Filing Data"""

    gstr1_turnover: float = 0.0
    gstr3b_turnover: float = 0.0
    gstr2a_purchases: float = 0.0
    gstr9_annual: float = 0.0
    filing_period: str
    confidence_score: float = 1.0
    source: str = "GSTN/API"


class BankStatement(BaseModel):
    """Bank Statement Data"""

    total_receipts: float = 0.0
    total_payments: float = 0.0
    average_balance: float = 0.0
    month_end_balance: float = 0.0
    total_cheques_issued: int = 0
    cheque_returns: int = 0
    round_cash_withdrawals: float = 0.0
    salary_credits_count: int = 0
    emi_bounce_count: int = 0
    period: str
    confidence_score: float = 1.0
    source: str = "Bank Statement"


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
    reported_capacity_utilization: float = 0.0
    year: str
    confidence_score: float = 1.0
    source: str = "Audited Financials"


class GSTForensicFlag(BaseModel):
    """GST Forensic Analysis Flag"""

    flag_type: str
    severity: RiskLevel
    description: str
    evidence: str
    impact: str
    source: str
    confidence_score: float = 0.9


class ResearchFinding(BaseModel):
    """Research Agent Finding"""

    category: str  # promoter, company, sector, legal, regulatory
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


class SiteVisitInsight(BaseModel):
    """AI-structured insight extracted from site visit notes/voice"""

    transcription: str = ""
    extracted_capacity_utilization: Optional[float] = None
    workforce_signal: str = "unknown"
    inventory_signal: str = "unknown"
    equipment_signal: str = "unknown"
    risk_flags: List[str] = Field(default_factory=list)


class CIBILSnapshot(BaseModel):
    """Parsed CIBIL commercial summary"""

    cmr_score: Optional[int] = None
    overdue_amount: float = 0.0
    suit_filed_count: int = 0
    write_off_amount: float = 0.0
    max_days_past_due: int = 0
    confidence_score: float = 0.0


class BankAnalyticsSignal(BaseModel):
    """Signal generated from deep bank statement analytics"""

    signal_type: str
    severity: RiskLevel
    value: float
    threshold: float
    description: str
    source: str = "Bank Statement Intelligence"


class BankAnalyticsResult(BaseModel):
    """Aggregated bank statement intelligence"""

    health_score: float = 0.0
    inward_outward_ratio: float = 0.0
    cheque_return_rate: float = 0.0
    month_end_spike_ratio: float = 0.0
    salary_stability_score: float = 0.0
    signals: List[BankAnalyticsSignal] = Field(default_factory=list)
    narrative: str = ""


class RegulatoryCheck(BaseModel):
    """Result of an individual regulation check"""

    regulation: str
    status: str  # COMPLIANT / REVIEW / FLAGGED
    risk_level: RiskLevel
    finding: str
    action_required: str


class RegulatoryAssessment(BaseModel):
    """Combined regulatory risk assessment"""

    overall_risk: RiskLevel = RiskLevel.LOW
    checks: List[RegulatoryCheck] = Field(default_factory=list)
    summary: str = ""


class SourceConfidence(BaseModel):
    """Confidence score attached to a source stream"""

    source_name: str
    confidence: float
    confidence_level: ConfidenceLevel
    rationale: str


class FeatureContribution(BaseModel):
    """SHAP-style feature contribution (surrogate for this prototype)"""

    feature: str
    value: float
    contribution: float
    direction: str
    evidence: str


class MLScoringResult(BaseModel):
    """Machine-learning scoring result and explainability payload"""

    model_name: str
    model_version: str
    score: float
    risk_probability: float
    top_feature_contributions: List[FeatureContribution] = Field(default_factory=list)


class FiveCsScore(BaseModel):
    """Five Cs Credit Assessment"""

    character_score: float = 0.0
    character_details: Dict[str, Any] = Field(default_factory=dict)

    capacity_score: float = 0.0
    capacity_details: Dict[str, Any] = Field(default_factory=dict)

    capital_score: float = 0.0
    capital_details: Dict[str, Any] = Field(default_factory=dict)

    collateral_score: float = 0.0
    collateral_details: Dict[str, Any] = Field(default_factory=dict)

    conditions_score: float = 0.0
    conditions_details: Dict[str, Any] = Field(default_factory=dict)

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
    reasoning_chain: List[ReasoningStep] = Field(default_factory=list)
    key_conditions: List[str] = Field(default_factory=list)
    top_risks: List[str] = Field(default_factory=list)
    top_strengths: List[str] = Field(default_factory=list)
    confidence_score: float


class CompanyProfile(BaseModel):
    """Company Information"""

    company_name: str
    cin: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    sector: str = "Unknown"
    nic_code: Optional[str] = None
    geography: Optional[str] = None
    listed_entity: bool = False
    incorporation_date: Optional[str] = None
    promoter_name: str = "Unknown"
    requested_loan_amount: float = 0.0


class CreditAppraisalRequest(BaseModel):
    """Complete Credit Appraisal Request"""

    company_profile: CompanyProfile
    gst_data: Optional[List[GSTData]] = Field(default_factory=list)
    bank_statements: Optional[List[BankStatement]] = Field(default_factory=list)
    financial_statements: Optional[List[FinancialMetrics]] = Field(default_factory=list)
    site_visit: Optional[SiteVisitObservation] = None
    site_visit_voice_note: Optional[str] = None
    cibil_report_text: Optional[str] = None
    uploaded_documents: List[str] = Field(default_factory=list)


class CreditAppraisalResponse(BaseModel):
    """Complete Credit Appraisal Response"""

    request_id: str
    company_name: str
    timestamp: datetime

    # Analysis Results
    gst_forensics: List[GSTForensicFlag]
    bank_analytics: BankAnalyticsResult
    research_findings: List[ResearchFinding]
    regulatory_assessment: RegulatoryAssessment
    cibil_snapshot: Optional[CIBILSnapshot] = None
    site_visit_insight: Optional[SiteVisitInsight] = None
    ml_scoring: Optional[MLScoringResult] = None
    five_cs_score: FiveCsScore

    # Final Recommendation
    recommendation: CreditRecommendation

    # Audit Trail
    source_confidence: List[SourceConfidence] = Field(default_factory=list)
    processing_time: float
    data_sources_used: List[str]
    confidence_score: float
