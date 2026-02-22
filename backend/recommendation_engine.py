from typing import List, Dict, Any, Tuple
from models import (
    FiveCsScore, CreditRecommendation, DecisionType, ReasoningStep,
    FinancialMetrics, GSTForensicFlag, ResearchFinding, SiteVisitObservation,
    RiskLevel
)

class RecommendationEngine:
    """
    Five Cs Credit Scoring and Explainable Recommendation Engine
    Generates transparent, evidence-based credit decisions
    """
    
    def __init__(self):
        self.base_rate = 9.0  # Base lending rate (%)
        self.weights = {
            'character': 0.25,
            'capacity': 0.30,
            'capital': 0.20,
            'collateral': 0.15,
            'conditions': 0.10
        }
        self.dscr_threshold = 1.2
        self.min_score = 60.0  # Minimum score for approval
    
    def generate_recommendation(
        self,
        financial_data: List[FinancialMetrics],
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        site_visit: SiteVisitObservation = None,
        requested_amount: float = 0.0
    ) -> Tuple[FiveCsScore, CreditRecommendation]:
        """Generate complete credit recommendation with Five Cs analysis"""
        
        # Calculate Five Cs scores
        five_cs = self._calculate_five_cs(
            financial_data, gst_flags, research_findings, site_visit
        )
        
        # Determine decision
        decision, recommended_amount, reasoning = self._make_decision(
            five_cs, financial_data, gst_flags, research_findings, 
            site_visit, requested_amount
        )
        
        # Calculate risk premium
        risk_premium = self._calculate_risk_premium(
            five_cs, gst_flags, research_findings
        )
        
        # Generate conditions
        conditions = self._generate_conditions(
            gst_flags, research_findings, site_visit, five_cs
        )
        
        # Extract top risks and strengths
        top_risks, top_strengths = self._identify_risks_strengths(
            five_cs, gst_flags, research_findings, financial_data
        )
        
        recommendation = CreditRecommendation(
            decision=decision,
            recommended_amount=recommended_amount,
            requested_amount=requested_amount,
            interest_rate=self.base_rate + risk_premium,
            base_rate=self.base_rate,
            risk_premium=risk_premium,
            reasoning_chain=reasoning,
            key_conditions=conditions,
            top_risks=top_risks,
            top_strengths=top_strengths,
            confidence_score=five_cs.overall_score / 100.0
        )
        
        return five_cs, recommendation
    
    def _calculate_five_cs(
        self,
        financial_data: List[FinancialMetrics],
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        site_visit: SiteVisitObservation = None
    ) -> FiveCsScore:
        """Calculate Five Cs scores"""
        
        # CHARACTER (25%)
        character_score, character_details = self._score_character(
            research_findings, gst_flags
        )
        
        # CAPACITY (30%)
        capacity_score, capacity_details = self._score_capacity(
            financial_data, site_visit
        )
        
        # CAPITAL (20%)
        capital_score, capital_details = self._score_capital(financial_data)
        
        # COLLATERAL (15%) - Simplified for demo
        collateral_score = 70.0
        collateral_details = {'note': 'Collateral assessment pending detailed valuation'}
        
        # CONDITIONS (10%)
        conditions_score, conditions_details = self._score_conditions(
            research_findings
        )
        
        # Calculate overall score
        overall_score = (
            character_score * self.weights['character'] +
            capacity_score * self.weights['capacity'] +
            capital_score * self.weights['capital'] +
            collateral_score * self.weights['collateral'] +
            conditions_score * self.weights['conditions']
        )
        
        return FiveCsScore(
            character_score=character_score,
            character_details=character_details,
            capacity_score=capacity_score,
            capacity_details=capacity_details,
            capital_score=capital_score,
            capital_details=capital_details,
            collateral_score=collateral_score,
            collateral_details=collateral_details,
            conditions_score=conditions_score,
            conditions_details=conditions_details,
            overall_score=overall_score
        )
    
    def _score_character(
        self, 
        research_findings: List[ResearchFinding],
        gst_flags: List[GSTForensicFlag]
    ) -> Tuple[float, Dict[str, Any]]:
        """Score CHARACTER (25%)"""
        base_score = 80.0
        details = {}
        
        # Deduct for negative research findings
        promoter_negative = [f for f in research_findings 
                            if f.category == 'promoter' and f.sentiment == 'negative']
        if promoter_negative:
            deduction = min(len(promoter_negative) * 10, 30)
            base_score -= deduction
            details['promoter_issues'] = len(promoter_negative)
        
        # Deduct for critical GST flags
        critical_flags = [f for f in gst_flags if f.severity == RiskLevel.CRITICAL]
        if critical_flags:
            base_score -= 20
            details['gst_integrity_issues'] = len(critical_flags)
        
        details['score'] = max(base_score, 0)
        return max(base_score, 0), details
    
    def _score_capacity(
        self,
        financial_data: List[FinancialMetrics],
        site_visit: SiteVisitObservation = None
    ) -> Tuple[float, Dict[str, Any]]:
        """Score CAPACITY (30%)"""
        if not financial_data:
            return 50.0, {'note': 'Insufficient financial data'}
        
        latest = financial_data[-1]
        details = {
            'dscr': latest.dscr,
            'interest_coverage': latest.interest_coverage
        }
        
        score = 50.0
        
        # DSCR scoring
        if latest.dscr >= 2.0:
            score += 30
        elif latest.dscr >= 1.5:
            score += 20
        elif latest.dscr >= 1.2:
            score += 10
        else:
            score -= 10
        
        # Interest coverage
        if latest.interest_coverage >= 3.0:
            score += 20
        elif latest.interest_coverage >= 2.0:
            score += 10
        
        # Adjust for site visit observations
        if site_visit and site_visit.capacity_utilization < 50:
            deduction = (50 - site_visit.capacity_utilization) * 0.5
            score -= deduction
            details['capacity_utilization_concern'] = site_visit.capacity_utilization
        
        return max(min(score, 100), 0), details
    
    def _score_capital(
        self,
        financial_data: List[FinancialMetrics]
    ) -> Tuple[float, Dict[str, Any]]:
        """Score CAPITAL (20%)"""
        if not financial_data:
            return 50.0, {'note': 'Insufficient financial data'}
        
        latest = financial_data[-1]
        details = {
            'debt_equity_ratio': latest.debt_equity_ratio,
            'net_worth': latest.net_worth
        }
        
        score = 50.0
        
        # Debt-Equity ratio
        if latest.debt_equity_ratio <= 1.0:
            score += 30
        elif latest.debt_equity_ratio <= 2.0:
            score += 20
        elif latest.debt_equity_ratio <= 3.0:
            score += 10
        else:
            score -= 10
        
        # Net worth adequacy
        if latest.net_worth > 100000000:  # > 10 Cr
            score += 20
        elif latest.net_worth > 50000000:  # > 5 Cr
            score += 10
        
        return max(min(score, 100), 0), details
    
    def _score_conditions(
        self,
        research_findings: List[ResearchFinding]
    ) -> Tuple[float, Dict[str, Any]]:
        """Score CONDITIONS (10%)"""
        base_score = 70.0
        details = {}
        
        # Sector sentiment
        sector_findings = [f for f in research_findings if f.category == 'sector']
        if sector_findings:
            negative_sector = [f for f in sector_findings if f.sentiment == 'negative']
            if negative_sector:
                base_score -= len(negative_sector) * 10
                details['sector_headwinds'] = len(negative_sector)
        
        # Legal environment
        legal_findings = [f for f in research_findings if f.category == 'legal']
        if legal_findings:
            base_score -= len(legal_findings) * 5
            details['legal_issues'] = len(legal_findings)
        
        return max(base_score, 0), details
    
    def _make_decision(
        self,
        five_cs: FiveCsScore,
        financial_data: List[FinancialMetrics],
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        site_visit: SiteVisitObservation,
        requested_amount: float
    ) -> Tuple[DecisionType, float, List[ReasoningStep]]:
        """Make credit decision with reasoning chain"""
        
        reasoning = []
        
        # Check for critical red flags
        critical_flags = [f for f in gst_flags if f.severity == RiskLevel.CRITICAL]
        if critical_flags:
            reasoning.append(ReasoningStep(
                step="Critical GST anomaly detected",
                explanation=f"Found {len(critical_flags)} critical GST red flags",
                evidence=critical_flags[0].description,
                source=critical_flags[0].source,
                impact="HIGH RISK - Potential fraud indicators"
            ))
            return DecisionType.REJECT, 0.0, reasoning
        
        # Check overall score
        if five_cs.overall_score < self.min_score:
            reasoning.append(ReasoningStep(
                step="Overall credit score below threshold",
                explanation=f"Five Cs score: {five_cs.overall_score:.1f} (minimum: {self.min_score})",
                evidence=f"Character: {five_cs.character_score:.1f}, Capacity: {five_cs.capacity_score:.1f}",
                source="Five Cs Analysis",
                impact="Insufficient creditworthiness"
            ))
            return DecisionType.REJECT, 0.0, reasoning
        
        # Calculate recommended amount based on DSCR
        if financial_data:
            latest = financial_data[-1]
            
            # Adjust for site visit capacity utilization
            capacity_factor = 1.0
            if site_visit and site_visit.capacity_utilization < 80:
                capacity_factor = site_visit.capacity_utilization / 80.0
                reasoning.append(ReasoningStep(
                    step="Capacity utilization adjustment",
                    explanation=f"Site visit shows {site_visit.capacity_utilization}% capacity utilization",
                    evidence=f"Observed capacity: {site_visit.capacity_utilization}%",
                    source="Site Visit Observation",
                    impact=f"Reducing loan amount by {(1-capacity_factor)*100:.0f}%"
                ))
            
            # Calculate safe lending amount
            max_safe_amount = (latest.ebitda * 0.7 * capacity_factor) / 0.15  # Simplified
            recommended_amount = min(requested_amount, max_safe_amount)
            
            reasoning.append(ReasoningStep(
                step="Loan amount determination",
                explanation=f"Based on DSCR of {latest.dscr:.2f}x and capacity utilization",
                evidence=f"EBITDA: ₹{latest.ebitda/10000000:.2f} Cr, Requested: ₹{requested_amount/10000000:.2f} Cr",
                source="Financial Analysis",
                impact=f"Recommended: ₹{recommended_amount/10000000:.2f} Cr"
            ))
            
            if recommended_amount < requested_amount:
                decision = DecisionType.CONDITIONAL
            else:
                decision = DecisionType.APPROVE
        else:
            recommended_amount = requested_amount * 0.7
            decision = DecisionType.CONDITIONAL
        
        return decision, recommended_amount, reasoning
    
    def _calculate_risk_premium(
        self,
        five_cs: FiveCsScore,
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding]
    ) -> float:
        """Calculate risk premium in basis points"""
        premium = 0.0
        
        # Base premium from score
        if five_cs.overall_score < 70:
            premium += 2.0
        elif five_cs.overall_score < 80:
            premium += 1.0
        
        # GST flags
        high_flags = [f for f in gst_flags if f.severity == RiskLevel.HIGH]
        premium += len(high_flags) * 0.5
        
        # Negative research
        negative_findings = [f for f in research_findings if f.sentiment == 'negative']
        premium += len(negative_findings) * 0.25
        
        return min(premium, 5.0)  # Cap at 5%
    
    def _generate_conditions(
        self,
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        site_visit: SiteVisitObservation,
        five_cs: FiveCsScore
    ) -> List[str]:
        """Generate loan conditions"""
        conditions = []
        
        if site_visit and site_visit.capacity_utilization < 60:
            conditions.append("Quarterly capacity utilization reporting mandatory")
        
        if gst_flags:
            conditions.append("Monthly GST filing compliance certificate required")
        
        if site_visit and 'notice' in site_visit.environmental_compliance.lower():
            conditions.append("Environmental compliance certificate before disbursement")
        
        if five_cs.character_score < 70:
            conditions.append("Pledge of promoter shares covering 1.5x loan amount")
        
        conditions.append("Quarterly financial statements submission")
        
        return conditions
    
    def _identify_risks_strengths(
        self,
        five_cs: FiveCsScore,
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        financial_data: List[FinancialMetrics]
    ) -> Tuple[List[str], List[str]]:
        """Identify top 3 risks and strengths"""
        risks = []
        strengths = []
        
        # Risks
        if gst_flags:
            risks.append(f"{len(gst_flags)} GST anomalies detected requiring investigation")
        
        negative_findings = [f for f in research_findings if f.sentiment == 'negative']
        if negative_findings:
            risks.append(f"Negative news/research findings: {len(negative_findings)} items")
        
        if financial_data and financial_data[-1].dscr < 1.5:
            risks.append(f"Low DSCR of {financial_data[-1].dscr:.2f}x")
        
        # Strengths
        if five_cs.character_score >= 80:
            strengths.append("Strong promoter track record and integrity")
        
        if financial_data and financial_data[-1].dscr >= 2.0:
            strengths.append(f"Excellent debt servicing capacity (DSCR: {financial_data[-1].dscr:.2f}x)")
        
        if not gst_flags:
            strengths.append("Clean GST compliance record")
        
        return risks[:3], strengths[:3]
