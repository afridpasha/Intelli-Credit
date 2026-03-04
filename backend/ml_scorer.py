from typing import List, Optional

from models import (
    BankAnalyticsResult,
    CIBILSnapshot,
    FeatureContribution,
    FinancialMetrics,
    GSTForensicFlag,
    MLScoringResult,
    RegulatoryAssessment,
    ResearchFinding,
    RiskLevel,
    SiteVisitInsight,
)


class MLScoringEngine:
    """
    Surrogate ML scoring engine with SHAP-style feature attributions.
    It is deterministic for demo/test stability, while exposing a model-card
    like output that can be swapped with real XGBoost/LightGBM inference.
    """

    def __init__(self):
        self.model_name = "LightGBM_XGBoost_Ensemble_Surrogate"
        self.model_version = "v0.3.0-hackathon"

    def score(
        self,
        financial_data: List[FinancialMetrics],
        gst_flags: List[GSTForensicFlag],
        bank_analytics: Optional[BankAnalyticsResult],
        research_findings: List[ResearchFinding],
        regulatory_assessment: Optional[RegulatoryAssessment],
        cibil_snapshot: Optional[CIBILSnapshot],
        site_visit_insight: Optional[SiteVisitInsight],
    ) -> MLScoringResult:
        base_score = 65.0
        score = base_score
        contributions: List[FeatureContribution] = []

        latest = financial_data[-1] if financial_data else None
        if latest:
            dscr_impact = self._dscr_impact(latest.dscr)
            score += dscr_impact
            contributions.append(
                self._contribution(
                    "dscr",
                    latest.dscr,
                    dscr_impact,
                    f"Debt service coverage ratio at {latest.dscr:.2f}x.",
                )
            )

            icr_impact = self._interest_coverage_impact(latest.interest_coverage)
            score += icr_impact
            contributions.append(
                self._contribution(
                    "interest_coverage",
                    latest.interest_coverage,
                    icr_impact,
                    f"Interest coverage at {latest.interest_coverage:.2f}x.",
                )
            )

            leverage_impact = self._leverage_impact(latest.debt_equity_ratio)
            score += leverage_impact
            contributions.append(
                self._contribution(
                    "debt_equity_ratio",
                    latest.debt_equity_ratio,
                    leverage_impact,
                    f"Debt-equity ratio at {latest.debt_equity_ratio:.2f}.",
                )
            )

        critical_flags = len([f for f in gst_flags if f.severity == RiskLevel.CRITICAL])
        high_flags = len([f for f in gst_flags if f.severity == RiskLevel.HIGH])
        gst_impact = -(critical_flags * 12.0 + high_flags * 6.0)
        if gst_impact != 0:
            score += gst_impact
            contributions.append(
                self._contribution(
                    "gst_forensics_risk",
                    float(critical_flags + high_flags),
                    gst_impact,
                    f"{critical_flags} critical and {high_flags} high GST risk flags.",
                )
            )

        if bank_analytics:
            bank_impact = (bank_analytics.health_score - 60.0) / 4.0
            score += bank_impact
            contributions.append(
                self._contribution(
                    "bank_health_score",
                    bank_analytics.health_score,
                    bank_impact,
                    f"Bank statement health score {bank_analytics.health_score:.1f}/100.",
                )
            )

        promoter_negative = len(
            [
                finding
                for finding in research_findings
                if finding.category == "promoter" and finding.sentiment == "negative"
            ]
        )
        if promoter_negative:
            promoter_impact = -min(18.0, promoter_negative * 6.0)
            score += promoter_impact
            contributions.append(
                self._contribution(
                    "promoter_risk_events",
                    float(promoter_negative),
                    promoter_impact,
                    "Negative promoter intelligence findings from secondary research.",
                )
            )

        legal_negative = len(
            [
                finding
                for finding in research_findings
                if finding.category == "legal" and finding.sentiment == "negative"
            ]
        )
        if legal_negative:
            legal_impact = -min(15.0, legal_negative * 4.0)
            score += legal_impact
            contributions.append(
                self._contribution(
                    "litigation_exposure",
                    float(legal_negative),
                    legal_impact,
                    "Adverse litigation findings surfaced by legal intelligence.",
                )
            )

        if regulatory_assessment:
            risk_impact_map = {
                RiskLevel.LOW: 2.0,
                RiskLevel.MEDIUM: -4.0,
                RiskLevel.HIGH: -8.0,
                RiskLevel.CRITICAL: -12.0,
            }
            regulatory_impact = risk_impact_map[regulatory_assessment.overall_risk]
            score += regulatory_impact
            contributions.append(
                self._contribution(
                    "regulatory_risk",
                    float(risk_impact_map[regulatory_assessment.overall_risk]),
                    regulatory_impact,
                    f"Regulatory risk assessed as {regulatory_assessment.overall_risk.value}.",
                )
            )

        if cibil_snapshot and cibil_snapshot.cmr_score is not None:
            cmr_impact = self._cmr_impact(cibil_snapshot.cmr_score)
            score += cmr_impact
            contributions.append(
                self._contribution(
                    "cibil_cmr_score",
                    float(cibil_snapshot.cmr_score),
                    cmr_impact,
                    f"CIBIL CMR parsed at {cibil_snapshot.cmr_score}.",
                )
            )

        if site_visit_insight:
            site_impact = 0.0
            if any("Capacity conflict" in flag for flag in site_visit_insight.risk_flags):
                site_impact -= 6.0
            if site_visit_insight.inventory_signal == "risk":
                site_impact -= 3.0
            if site_visit_insight.workforce_signal == "low":
                site_impact -= 2.0
            if site_impact != 0.0:
                score += site_impact
                contributions.append(
                    self._contribution(
                        "site_visit_risk",
                        float(len(site_visit_insight.risk_flags)),
                        site_impact,
                        "Primary insight portal detected field-level operational risks.",
                    )
                )

        final_score = max(0.0, min(100.0, score))
        risk_probability = max(0.0, min(1.0, 1.0 - (final_score / 100.0)))
        top_contributions = sorted(
            contributions, key=lambda item: abs(item.contribution), reverse=True
        )[:5]

        return MLScoringResult(
            model_name=self.model_name,
            model_version=self.model_version,
            score=round(final_score, 2),
            risk_probability=round(risk_probability, 4),
            top_feature_contributions=top_contributions,
        )

    def _contribution(
        self,
        feature: str,
        value: float,
        contribution: float,
        evidence: str,
    ) -> FeatureContribution:
        direction = "positive" if contribution >= 0 else "negative"
        return FeatureContribution(
            feature=feature,
            value=round(value, 4),
            contribution=round(contribution, 4),
            direction=direction,
            evidence=evidence,
        )

    @staticmethod
    def _dscr_impact(dscr: float) -> float:
        if dscr >= 2.0:
            return 10.0
        if dscr >= 1.5:
            return 6.0
        if dscr >= 1.2:
            return 2.0
        return -10.0

    @staticmethod
    def _interest_coverage_impact(coverage: float) -> float:
        if coverage >= 3.0:
            return 6.0
        if coverage >= 2.0:
            return 3.0
        if coverage >= 1.5:
            return 0.0
        return -6.0

    @staticmethod
    def _leverage_impact(de_ratio: float) -> float:
        if de_ratio <= 1.0:
            return 5.0
        if de_ratio <= 2.0:
            return 2.0
        if de_ratio <= 3.0:
            return -2.0
        return -7.0

    @staticmethod
    def _cmr_impact(cmr_score: int) -> float:
        # CMR scale varies by report design; this heuristic keeps behavior explicit.
        if cmr_score >= 7:
            return 5.0
        if cmr_score >= 5:
            return 2.0
        if cmr_score >= 3:
            return -2.0
        return -6.0
