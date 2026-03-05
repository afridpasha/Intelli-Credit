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
    nach_mandate_count: int = 0
    transaction_count: int = 0
    opening_balance: float = 0.0
    closing_balance: float = 0.0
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
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PromoterRiskProfile(BaseModel):
    """Structured output of Agent 2A promoter intelligence."""

    promoter_name: str
    risk_score: float = 0.0
    risk_level: RiskLevel = RiskLevel.LOW
    adverse_event_count: int = 0
    npa_mentions: int = 0
    sebi_enforcement_mentions: int = 0
    court_case_mentions: int = 0
    rbi_wilful_defaulter_mentions: int = 0
    mca_directorship_mentions: int = 0
    key_findings: List[ResearchFinding] = Field(default_factory=list)


class MonthlySentimentPoint(BaseModel):
    """Monthly sentiment bucket for company timeline."""

    month: str
    positive_count: int = 0
    negative_count: int = 0
    neutral_count: int = 0
    net_sentiment: float = 0.0


class EmployeeCountSignal(BaseModel):
    """Employee count signal extracted from public web evidence."""

    source: str
    url: Optional[str] = None
    observed_date: Optional[str] = None
    employee_count: Optional[int] = None
    note: str = ""


class CompanySentimentTimeline(BaseModel):
    """Structured output of Agent 2B company intelligence."""

    company_name: str
    lookback_months: int = 24
    overall_sentiment: str = "neutral"
    monthly_sentiment: List[MonthlySentimentPoint] = Field(default_factory=list)
    employee_count_signals: List[EmployeeCountSignal] = Field(default_factory=list)
    employee_count_trend: str = "unknown"
    employee_count_change_pct: Optional[float] = None
    supply_chain_signals: List[ResearchFinding] = Field(default_factory=list)
    customer_concentration_signals: List[ResearchFinding] = Field(default_factory=list)
    key_company_events: List[ResearchFinding] = Field(default_factory=list)


class SectorOutlook(BaseModel):
    """Structured output of Agent 2C sector intelligence."""

    sector: str
    nic_code: Optional[str] = None
    outlook: str = "neutral"
    rbi_master_direction_findings: List[ResearchFinding] = Field(default_factory=list)
    sebi_regulatory_change_findings: List[ResearchFinding] = Field(default_factory=list)
    ministry_policy_findings: List[ResearchFinding] = Field(default_factory=list)
    rbi_fsr_npa_findings: List[ResearchFinding] = Field(default_factory=list)
    key_headwinds: List[str] = Field(default_factory=list)
    key_tailwinds: List[str] = Field(default_factory=list)


class LitigationExposure(BaseModel):
    """Structured output of Agent 2D legal intelligence."""

    company_name: str
    promoter_name: Optional[str] = None
    total_cases: int = 0
    civil_cases: int = 0
    criminal_cases: int = 0
    nclt_nclat_cases: int = 0
    drt_cases: int = 0
    gst_dispute_cases: int = 0
    amount_at_stake_inr: float = 0.0
    high_severity_cases: List[ResearchFinding] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW


class RegulatoryFlag(BaseModel):
    """Structured output of Agent 2E regulatory compliance checks."""

    area: str
    status: str  # CLEAR / REVIEW / FLAGGED
    risk_level: RiskLevel
    finding: str
    action_required: str
    supporting_sources: List[str] = Field(default_factory=list)


class Agent2ResearchState(BaseModel):
    """Shared-state output for Agent 2 orchestration."""

    promoter_risk_profile: Optional[PromoterRiskProfile] = None
    company_sentiment_timeline: CompanySentimentTimeline
    sector_outlook: Optional[SectorOutlook] = None
    litigation_exposure: LitigationExposure
    regulatory_flags: List[RegulatoryFlag] = Field(default_factory=list)
    findings: List[ResearchFinding] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.now)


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
    image_assessment: Dict[str, Any] = Field(default_factory=dict)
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
    nach_dependency_ratio: float = 0.0
    signals: List[BankAnalyticsSignal] = Field(default_factory=list)
    narrative: str = ""


class FinancialIntelligenceResult(BaseModel):
    """Financial statement intelligence output for Agent 1."""

    ratio_catalog: Dict[str, Optional[float]] = Field(default_factory=dict)
    ratio_coverage_count: int = 0
    accounting_standard: str = "UNKNOWN"
    auditor_qualifications: List[str] = Field(default_factory=list)
    depreciation_policy_flags: List[str] = Field(default_factory=list)
    red_flags: List[str] = Field(default_factory=list)
    source: str = "Financial Statement Intelligence"


class LegalCaseRecord(BaseModel):
    case_id: str = ""
    forum: str = ""
    case_type: str = ""
    status: str = ""
    amount_at_stake: float = 0.0
    filed_date: Optional[str] = None
    summary: str = ""


class ChargeRecord(BaseModel):
    charge_id: str = ""
    lender_name: str = ""
    amount_secured: float = 0.0
    creation_date: Optional[str] = None
    satisfaction_date: Optional[str] = None
    status: str = ""


class LegalIntelligenceResult(BaseModel):
    """Legal scanner output for Agent 1."""

    mca_charges: List[ChargeRecord] = Field(default_factory=list)
    ecourts_cases: List[LegalCaseRecord] = Field(default_factory=list)
    extracted_covenants: List[str] = Field(default_factory=list)
    risk_flags: List[str] = Field(default_factory=list)
    source: str = "Legal Document Scanner"


class ParsedDocumentResult(BaseModel):
    """Per-document parsed output from Universal Document Parser."""

    file_name: str
    document_type: str = "unknown"
    language: str = "unknown"
    ocr_engine: str = "native"
    ocr_quality_score: float = 0.0
    page_count: int = 0
    extracted_text_chars: int = 0
    extracted_fields: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)


class Agent1IngestionRequest(BaseModel):
    """Agent 1 input contract."""

    company_profile: "CompanyProfile"
    gst_data: List[GSTData] = Field(default_factory=list)
    bank_statements: List[BankStatement] = Field(default_factory=list)
    financial_statements: List[FinancialMetrics] = Field(default_factory=list)
    site_visit: Optional[SiteVisitObservation] = None
    site_visit_voice_note: Optional[str] = None
    site_visit_photo_path: Optional[str] = None
    cibil_report_text: Optional[str] = None
    uploaded_documents: List[str] = Field(default_factory=list)
    gst_period_from: Optional[str] = None
    gst_period_to: Optional[str] = None
    use_live_gst: bool = False
    use_live_cibil: bool = False
    use_live_mca: bool = False
    use_live_ecourts: bool = False
    persist_to_databricks: bool = True


class Agent1IngestionResponse(BaseModel):
    """Agent 1 output contract."""

    application_id: str
    company_name: str
    parsed_documents: List[ParsedDocumentResult] = Field(default_factory=list)
    gst_forensics: List[GSTForensicFlag] = Field(default_factory=list)
    bank_analytics: Optional[BankAnalyticsResult] = None
    financial_intelligence: Optional[FinancialIntelligenceResult] = None
    legal_intelligence: Optional[LegalIntelligenceResult] = None
    cibil_snapshot: Optional[CIBILSnapshot] = None
    site_visit_insight: Optional[SiteVisitInsight] = None
    silver_write_result: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    generated_at: datetime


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
    agent2_research: Optional[Agent2ResearchState] = None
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


# Resolve forward references for models declared before CompanyProfile.
Agent1IngestionRequest.model_rebuild()
