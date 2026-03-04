from typing import Any, Dict, List, Optional, Tuple

from models import (
    BankAnalyticsResult,
    CIBILSnapshot,
    CreditRecommendation,
    DecisionType,
    FinancialMetrics,
    FiveCsScore,
    GSTForensicFlag,
    MLScoringResult,
    ReasoningStep,
    RegulatoryAssessment,
    ResearchFinding,
    RiskLevel,
    SiteVisitInsight,
    SiteVisitObservation,
)


class RecommendationEngine:
    """
    Five Cs + ML-assisted recommendation engine with transparent reasoning chain.
    """

    def __init__(self):
        self.base_rate = 9.0
        self.weights = {
            "character": 0.25,
            "capacity": 0.30,
            "capital": 0.20,
            "collateral": 0.15,
            "conditions": 0.10,
        }
        self.min_score = 60.0
        self.dscr_threshold = 1.2

    def generate_recommendation(
        self,
        financial_data: List[FinancialMetrics],
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        site_visit: Optional[SiteVisitObservation] = None,
        requested_amount: float = 0.0,
        bank_analytics: Optional[BankAnalyticsResult] = None,
        ml_scoring: Optional[MLScoringResult] = None,
        regulatory_assessment: Optional[RegulatoryAssessment] = None,
        cibil_snapshot: Optional[CIBILSnapshot] = None,
        site_visit_insight: Optional[SiteVisitInsight] = None,
    ) -> Tuple[FiveCsScore, CreditRecommendation]:
        five_cs = self._calculate_five_cs(
            financial_data=financial_data,
            gst_flags=gst_flags,
            research_findings=research_findings,
            site_visit=site_visit,
            bank_analytics=bank_analytics,
            regulatory_assessment=regulatory_assessment,
            cibil_snapshot=cibil_snapshot,
        )

        decision, recommended_amount, reasoning = self._make_decision(
            five_cs=five_cs,
            financial_data=financial_data,
            gst_flags=gst_flags,
            requested_amount=requested_amount,
            site_visit=site_visit,
            ml_scoring=ml_scoring,
            site_visit_insight=site_visit_insight,
        )

        risk_premium = self._calculate_risk_premium(
            five_cs=five_cs,
            gst_flags=gst_flags,
            research_findings=research_findings,
            ml_scoring=ml_scoring,
            regulatory_assessment=regulatory_assessment,
        )

        conditions = self._generate_conditions(
            gst_flags=gst_flags,
            site_visit=site_visit,
            five_cs=five_cs,
            regulatory_assessment=regulatory_assessment,
            site_visit_insight=site_visit_insight,
        )

        top_risks, top_strengths = self._identify_risks_strengths(
            five_cs=five_cs,
            gst_flags=gst_flags,
            research_findings=research_findings,
            financial_data=financial_data,
            bank_analytics=bank_analytics,
            regulatory_assessment=regulatory_assessment,
            cibil_snapshot=cibil_snapshot,
        )

        blended_confidence = self._confidence_score(five_cs.overall_score, ml_scoring)
        recommendation = CreditRecommendation(
            decision=decision,
            recommended_amount=recommended_amount,
            requested_amount=requested_amount,
            interest_rate=round(self.base_rate + risk_premium, 2),
            base_rate=self.base_rate,
            risk_premium=round(risk_premium, 2),
            reasoning_chain=reasoning,
            key_conditions=conditions,
            top_risks=top_risks,
            top_strengths=top_strengths,
            confidence_score=blended_confidence,
        )
        return five_cs, recommendation

    def _calculate_five_cs(
        self,
        financial_data: List[FinancialMetrics],
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        site_visit: Optional[SiteVisitObservation],
        bank_analytics: Optional[BankAnalyticsResult],
        regulatory_assessment: Optional[RegulatoryAssessment],
        cibil_snapshot: Optional[CIBILSnapshot],
    ) -> FiveCsScore:
        character_score, character_details = self._score_character(
            research_findings=research_findings,
            gst_flags=gst_flags,
            cibil_snapshot=cibil_snapshot,
        )
        capacity_score, capacity_details = self._score_capacity(
            financial_data=financial_data,
            site_visit=site_visit,
            bank_analytics=bank_analytics,
        )
        capital_score, capital_details = self._score_capital(financial_data)
        collateral_score = 70.0
        collateral_details = {
            "note": "Collateral score is placeholder until valuation ingestion is connected."
        }
        conditions_score, conditions_details = self._score_conditions(
            research_findings=research_findings,
            regulatory_assessment=regulatory_assessment,
        )

        overall_score = (
            character_score * self.weights["character"]
            + capacity_score * self.weights["capacity"]
            + capital_score * self.weights["capital"]
            + collateral_score * self.weights["collateral"]
            + conditions_score * self.weights["conditions"]
        )

        return FiveCsScore(
            character_score=round(character_score, 2),
            character_details=character_details,
            capacity_score=round(capacity_score, 2),
            capacity_details=capacity_details,
            capital_score=round(capital_score, 2),
            capital_details=capital_details,
            collateral_score=round(collateral_score, 2),
            collateral_details=collateral_details,
            conditions_score=round(conditions_score, 2),
            conditions_details=conditions_details,
            overall_score=round(overall_score, 2),
        )

    def _score_character(
        self,
        research_findings: List[ResearchFinding],
        gst_flags: List[GSTForensicFlag],
        cibil_snapshot: Optional[CIBILSnapshot],
    ) -> Tuple[float, Dict[str, Any]]:
        score = 80.0
        details: Dict[str, Any] = {}

        promoter_negative = [
            finding
            for finding in research_findings
            if finding.category == "promoter" and finding.sentiment == "negative"
        ]
        if promoter_negative:
            deduction = min(30.0, len(promoter_negative) * 8.0)
            score -= deduction
            details["promoter_negative_findings"] = len(promoter_negative)

        critical_flags = [flag for flag in gst_flags if flag.severity == RiskLevel.CRITICAL]
        if critical_flags:
            score -= 20.0
            details["critical_gst_integrity_flags"] = len(critical_flags)

        if cibil_snapshot:
            if cibil_snapshot.cmr_score is not None and cibil_snapshot.cmr_score < 4:
                score -= 12.0
                details["cibil_cmr_penalty"] = cibil_snapshot.cmr_score
            if cibil_snapshot.suit_filed_count > 0:
                score -= min(10.0, cibil_snapshot.suit_filed_count * 3.0)
                details["cibil_suit_filed_count"] = cibil_snapshot.suit_filed_count

        details["score"] = max(0.0, score)
        return max(0.0, score), details

    def _score_capacity(
        self,
        financial_data: List[FinancialMetrics],
        site_visit: Optional[SiteVisitObservation],
        bank_analytics: Optional[BankAnalyticsResult],
    ) -> Tuple[float, Dict[str, Any]]:
        if not financial_data:
            return 50.0, {"note": "Insufficient financial data."}

        latest = financial_data[-1]
        score = 50.0
        details: Dict[str, Any] = {
            "dscr": latest.dscr,
            "interest_coverage": latest.interest_coverage,
        }

        if latest.dscr >= 2.0:
            score += 30.0
        elif latest.dscr >= 1.5:
            score += 20.0
        elif latest.dscr >= 1.2:
            score += 10.0
        else:
            score -= 10.0

        if latest.interest_coverage >= 3.0:
            score += 20.0
        elif latest.interest_coverage >= 2.0:
            score += 10.0
        elif latest.interest_coverage < 1.5:
            score -= 8.0

        if site_visit and site_visit.capacity_utilization < 50:
            deduction = (50 - site_visit.capacity_utilization) * 0.5
            score -= deduction
            details["site_capacity_utilization"] = site_visit.capacity_utilization

        if bank_analytics:
            bank_adjustment = (bank_analytics.health_score - 60.0) / 5.0
            score += bank_adjustment
            details["bank_health_adjustment"] = round(bank_adjustment, 2)

        return max(0.0, min(100.0, score)), details

    def _score_capital(self, financial_data: List[FinancialMetrics]) -> Tuple[float, Dict[str, Any]]:
        if not financial_data:
            return 50.0, {"note": "Insufficient financial data."}

        latest = financial_data[-1]
        score = 50.0
        details = {
            "debt_equity_ratio": latest.debt_equity_ratio,
            "net_worth": latest.net_worth,
        }

        if latest.debt_equity_ratio <= 1.0:
            score += 30.0
        elif latest.debt_equity_ratio <= 2.0:
            score += 20.0
        elif latest.debt_equity_ratio <= 3.0:
            score += 8.0
        else:
            score -= 10.0

        if latest.net_worth > 100000000:
            score += 20.0
        elif latest.net_worth > 50000000:
            score += 10.0

        return max(0.0, min(100.0, score)), details

    def _score_conditions(
        self,
        research_findings: List[ResearchFinding],
        regulatory_assessment: Optional[RegulatoryAssessment],
    ) -> Tuple[float, Dict[str, Any]]:
        score = 70.0
        details: Dict[str, Any] = {}

        sector_negative = [
            finding
            for finding in research_findings
            if finding.category == "sector" and finding.sentiment == "negative"
        ]
        if sector_negative:
            score -= min(20.0, len(sector_negative) * 8.0)
            details["sector_headwinds"] = len(sector_negative)

        legal_negative = [
            finding
            for finding in research_findings
            if finding.category == "legal" and finding.sentiment == "negative"
        ]
        if legal_negative:
            score -= min(20.0, len(legal_negative) * 4.0)
            details["legal_issues"] = len(legal_negative)

        if regulatory_assessment:
            penalty_map = {
                RiskLevel.LOW: 0.0,
                RiskLevel.MEDIUM: 8.0,
                RiskLevel.HIGH: 15.0,
                RiskLevel.CRITICAL: 20.0,
            }
            penalty = penalty_map[regulatory_assessment.overall_risk]
            score -= penalty
            details["regulatory_risk"] = regulatory_assessment.overall_risk.value

        return max(0.0, score), details

    def _make_decision(
        self,
        five_cs: FiveCsScore,
        financial_data: List[FinancialMetrics],
        gst_flags: List[GSTForensicFlag],
        requested_amount: float,
        site_visit: Optional[SiteVisitObservation],
        ml_scoring: Optional[MLScoringResult],
        site_visit_insight: Optional[SiteVisitInsight],
    ) -> Tuple[DecisionType, float, List[ReasoningStep]]:
        reasoning: List[ReasoningStep] = []
        critical_flags = [flag for flag in gst_flags if flag.severity == RiskLevel.CRITICAL]
        if critical_flags:
            reasoning.append(
                ReasoningStep(
                    step="Critical GST anomaly gate",
                    explanation=f"Detected {len(critical_flags)} critical GST flags.",
                    evidence=critical_flags[0].description,
                    source=critical_flags[0].source,
                    impact="Reject path triggered due to integrity/fraud concerns.",
                )
            )
            return DecisionType.REJECT, 0.0, reasoning

        blended_score = five_cs.overall_score
        if ml_scoring:
            blended_score = (five_cs.overall_score * 0.6) + (ml_scoring.score * 0.4)
            top_feature = (
                ml_scoring.top_feature_contributions[0]
                if ml_scoring.top_feature_contributions
                else None
            )
            if top_feature:
                reasoning.append(
                    ReasoningStep(
                        step="ML explainability alignment",
                        explanation=(
                            f"Blended score uses Five Cs + ML surrogate: "
                            f"{blended_score:.1f}/100."
                        ),
                        evidence=(
                            f"Top feature {top_feature.feature} contribution "
                            f"{top_feature.contribution:+.2f}."
                        ),
                        source=f"{ml_scoring.model_name} ({ml_scoring.model_version})",
                        impact="Decision confidence adjusted with feature-level evidence.",
                    )
                )

        if blended_score < self.min_score:
            reasoning.append(
                ReasoningStep(
                    step="Score threshold check",
                    explanation=(
                        f"Blended score {blended_score:.1f} is below "
                        f"minimum threshold {self.min_score:.1f}."
                    ),
                    evidence=(
                        f"Five Cs={five_cs.overall_score:.1f}"
                        + (f", ML={ml_scoring.score:.1f}" if ml_scoring else "")
                    ),
                    source="Scoring Policy",
                    impact="Credit recommendation downgraded to reject.",
                )
            )
            return DecisionType.REJECT, 0.0, reasoning

        recommended_amount = requested_amount
        if financial_data:
            latest = financial_data[-1]
            capacity_factor = 1.0
            if site_visit and site_visit.capacity_utilization > 0:
                capacity_factor = min(1.0, site_visit.capacity_utilization / 80.0)
            if site_visit_insight and any(
                "Capacity conflict" in flag for flag in site_visit_insight.risk_flags
            ):
                capacity_factor *= 0.85

            max_safe_amount = (latest.ebitda * 0.7 * capacity_factor) / 0.15
            recommended_amount = min(requested_amount, max_safe_amount)

            reasoning.append(
                ReasoningStep(
                    step="Loan amount calibration",
                    explanation="Recommended amount calibrated against servicing capacity and site reality.",
                    evidence=(
                        f"EBITDA={latest.ebitda/10000000:.2f} Cr, "
                        f"Capacity factor={capacity_factor:.2f}, "
                        f"Max safe={max_safe_amount/10000000:.2f} Cr."
                    ),
                    source="Capacity and affordability model",
                    impact=f"Recommended amount set to INR {recommended_amount/10000000:.2f} Cr.",
                )
            )
        else:
            recommended_amount = requested_amount * 0.7
            reasoning.append(
                ReasoningStep(
                    step="Data fallback",
                    explanation="Limited financial history available; conservative cap applied.",
                    evidence="No validated financial metrics were available.",
                    source="Fallback policy",
                    impact=f"Recommended amount reduced to INR {recommended_amount/10000000:.2f} Cr.",
                )
            )

        decision = (
            DecisionType.CONDITIONAL
            if recommended_amount < requested_amount
            else DecisionType.APPROVE
        )
        return decision, max(0.0, recommended_amount), reasoning

    def _calculate_risk_premium(
        self,
        five_cs: FiveCsScore,
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        ml_scoring: Optional[MLScoringResult],
        regulatory_assessment: Optional[RegulatoryAssessment],
    ) -> float:
        premium = 0.0

        if five_cs.overall_score < 70:
            premium += 1.5
        elif five_cs.overall_score < 80:
            premium += 0.8

        high_or_critical = [
            flag for flag in gst_flags if flag.severity in (RiskLevel.HIGH, RiskLevel.CRITICAL)
        ]
        premium += len(high_or_critical) * 0.5

        negative_findings = [item for item in research_findings if item.sentiment == "negative"]
        premium += min(1.5, len(negative_findings) * 0.15)

        if ml_scoring and ml_scoring.score < 60:
            premium += 0.5

        if regulatory_assessment:
            addon = {
                RiskLevel.LOW: 0.0,
                RiskLevel.MEDIUM: 0.3,
                RiskLevel.HIGH: 0.7,
                RiskLevel.CRITICAL: 1.0,
            }
            premium += addon[regulatory_assessment.overall_risk]

        return min(5.0, premium)

    def _generate_conditions(
        self,
        gst_flags: List[GSTForensicFlag],
        site_visit: Optional[SiteVisitObservation],
        five_cs: FiveCsScore,
        regulatory_assessment: Optional[RegulatoryAssessment],
        site_visit_insight: Optional[SiteVisitInsight],
    ) -> List[str]:
        conditions: List[str] = []

        if site_visit and site_visit.capacity_utilization < 60:
            conditions.append("Quarterly plant capacity utilization report is mandatory.")

        if gst_flags:
            conditions.append("Monthly GST compliance certificate required during tenor.")

        if site_visit and "notice" in site_visit.environmental_compliance.lower():
            conditions.append("Environmental compliance certificate required before disbursement.")

        if site_visit_insight and any(
            "Capacity conflict" in flag for flag in site_visit_insight.risk_flags
        ):
            conditions.append("Independent technical audit to validate operational capacity.")

        if five_cs.character_score < 70:
            conditions.append("Promoter share pledge covering at least 1.5x sanctioned amount.")

        if regulatory_assessment:
            for check in regulatory_assessment.checks:
                if check.status in {"REVIEW", "FLAGGED"}:
                    conditions.append(check.action_required)

        conditions.append("Quarterly financial statement submission covenant.")
        return list(dict.fromkeys(conditions))[:6]

    def _identify_risks_strengths(
        self,
        five_cs: FiveCsScore,
        gst_flags: List[GSTForensicFlag],
        research_findings: List[ResearchFinding],
        financial_data: List[FinancialMetrics],
        bank_analytics: Optional[BankAnalyticsResult],
        regulatory_assessment: Optional[RegulatoryAssessment],
        cibil_snapshot: Optional[CIBILSnapshot],
    ) -> Tuple[List[str], List[str]]:
        risks: List[str] = []
        strengths: List[str] = []

        if gst_flags:
            risks.append(f"{len(gst_flags)} GST anomaly flags detected.")

        negative_findings = [item for item in research_findings if item.sentiment == "negative"]
        if negative_findings:
            risks.append(f"{len(negative_findings)} adverse external intelligence findings.")

        if financial_data and financial_data[-1].dscr < 1.5:
            risks.append(f"Low DSCR at {financial_data[-1].dscr:.2f}x.")

        if bank_analytics and bank_analytics.health_score < 55:
            risks.append("Bank cash-flow quality score is weak.")

        if regulatory_assessment and regulatory_assessment.overall_risk in (
            RiskLevel.HIGH,
            RiskLevel.CRITICAL,
        ):
            risks.append(
                f"Regulatory risk elevated ({regulatory_assessment.overall_risk.value})."
            )

        if cibil_snapshot and cibil_snapshot.cmr_score is not None and cibil_snapshot.cmr_score >= 7:
            strengths.append("Strong CIBIL commercial profile supports character quality.")

        if five_cs.character_score >= 80:
            strengths.append("Promoter and governance profile appears stable.")

        if financial_data and financial_data[-1].dscr >= 2.0:
            strengths.append(
                f"Strong debt servicing capacity (DSCR {financial_data[-1].dscr:.2f}x)."
            )

        if not gst_flags:
            strengths.append("Clean GST forensic profile with no material mismatches.")

        if bank_analytics and bank_analytics.health_score >= 70:
            strengths.append("Bank statement behavior indicates healthy cash discipline.")

        return risks[:3], strengths[:3]

    @staticmethod
    def _confidence_score(five_cs_score: float, ml_scoring: Optional[MLScoringResult]) -> float:
        if not ml_scoring:
            return round(max(0.0, min(1.0, five_cs_score / 100.0)), 4)
        blended = (five_cs_score * 0.5) + (ml_scoring.score * 0.5)
        return round(max(0.0, min(1.0, blended / 100.0)), 4)
