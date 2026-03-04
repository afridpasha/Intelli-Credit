from typing import List

from models import (
    CompanyProfile,
    FinancialMetrics,
    RegulatoryAssessment,
    RegulatoryCheck,
    ResearchFinding,
    RiskLevel,
)


class RegulatoryIntelligenceEngine:
    """
    Lightweight regulatory checker aligned with Indian lending context.
    The implementation is deterministic and transparent for demo reliability.
    """

    def __init__(self):
        self.restricted_sectors = {
            "crypto",
            "virtual asset",
            "online betting",
            "gambling",
        }
        self.high_watch_sectors = {"nbfc", "real estate", "pharma", "infrastructure"}

    def assess(
        self,
        company_profile: CompanyProfile,
        financial_data: List[FinancialMetrics],
        research_findings: List[ResearchFinding],
    ) -> RegulatoryAssessment:
        checks: List[RegulatoryCheck] = []

        checks.append(self._rbi_sector_check(company_profile))
        checks.append(self._sebi_disclosure_check(company_profile))
        checks.append(self._ibc_sarfaesi_check(financial_data, research_findings))
        checks.append(self._pmla_aml_check(research_findings))
        checks.append(self._companies_act_check(research_findings))

        overall_risk = self._aggregate_risk(checks)
        flagged = len([c for c in checks if c.status == "FLAGGED"])
        review = len([c for c in checks if c.status == "REVIEW"])

        summary = (
            f"{flagged} flagged and {review} review items across "
            f"{len(checks)} regulation checks."
        )

        return RegulatoryAssessment(
            overall_risk=overall_risk,
            checks=checks,
            summary=summary,
        )

    def _rbi_sector_check(self, company_profile: CompanyProfile) -> RegulatoryCheck:
        sector = (company_profile.sector or "").strip().lower()
        if sector in self.restricted_sectors:
            return RegulatoryCheck(
                regulation="RBI Sector Restriction Screening",
                status="FLAGGED",
                risk_level=RiskLevel.HIGH,
                finding=f"Sector '{company_profile.sector}' is in restricted/high-risk category.",
                action_required="Escalate for policy exception and enhanced due diligence.",
            )
        if sector in self.high_watch_sectors:
            return RegulatoryCheck(
                regulation="RBI Sector Restriction Screening",
                status="REVIEW",
                risk_level=RiskLevel.MEDIUM,
                finding=f"Sector '{company_profile.sector}' requires enhanced monitoring.",
                action_required="Apply tighter covenant package and periodic monitoring.",
            )
        return RegulatoryCheck(
            regulation="RBI Sector Restriction Screening",
            status="COMPLIANT",
            risk_level=RiskLevel.LOW,
            finding=f"No RBI sector restriction triggered for '{company_profile.sector}'.",
            action_required="No additional action required.",
        )

    def _sebi_disclosure_check(self, company_profile: CompanyProfile) -> RegulatoryCheck:
        if company_profile.listed_entity:
            return RegulatoryCheck(
                regulation="SEBI Disclosure Applicability",
                status="REVIEW",
                risk_level=RiskLevel.MEDIUM,
                finding="Borrower/promoter linked to listed entity; disclosure obligations apply.",
                action_required="Validate material disclosure and related-party governance trails.",
            )
        return RegulatoryCheck(
            regulation="SEBI Disclosure Applicability",
            status="COMPLIANT",
            risk_level=RiskLevel.LOW,
            finding="No listed-entity disclosure trigger identified.",
            action_required="No additional action required.",
        )

    def _ibc_sarfaesi_check(
        self,
        financial_data: List[FinancialMetrics],
        research_findings: List[ResearchFinding],
    ) -> RegulatoryCheck:
        latest = financial_data[-1] if financial_data else None
        legal_negative = [
            f
            for f in research_findings
            if f.category in {"legal", "regulatory"} and f.sentiment == "negative"
        ]
        severe_keywords = ("insolvency", "nclt", "drt", "cirp")
        severe_hits = sum(
            1
            for finding in legal_negative
            if any(word in finding.description.lower() for word in severe_keywords)
        )

        if severe_hits > 0:
            return RegulatoryCheck(
                regulation="IBC/SARFAESI Exposure",
                status="FLAGGED",
                risk_level=RiskLevel.HIGH,
                finding="IBC/DRT/NCLT-linked legal exposure identified.",
                action_required="Legal diligence and insolvency risk sign-off required before sanction.",
            )

        if latest and (latest.dscr < 1.1 or latest.debt_equity_ratio > 3.0):
            return RegulatoryCheck(
                regulation="IBC/SARFAESI Exposure",
                status="REVIEW",
                risk_level=RiskLevel.MEDIUM,
                finding="Leverage and debt-service profile may increase distress probability.",
                action_required="Run downside stress test and tighten recovery/security covenants.",
            )

        return RegulatoryCheck(
            regulation="IBC/SARFAESI Exposure",
            status="COMPLIANT",
            risk_level=RiskLevel.LOW,
            finding="No current insolvency signal detected from financial or legal data.",
            action_required="No additional action required.",
        )

    def _pmla_aml_check(self, research_findings: List[ResearchFinding]) -> RegulatoryCheck:
        aml_keywords = (
            "money laundering",
            "aml",
            "fema",
            "enforcement directorate",
            "hawala",
            "fraud",
        )
        hits = [
            f
            for f in research_findings
            if any(k in (f.title + " " + f.description).lower() for k in aml_keywords)
        ]
        if hits:
            return RegulatoryCheck(
                regulation="PMLA/FEMA AML Screening",
                status="FLAGGED",
                risk_level=RiskLevel.HIGH,
                finding=f"AML/FEMA risk indicators found in {len(hits)} external findings.",
                action_required="Enhanced AML review and compliance officer approval required.",
            )
        return RegulatoryCheck(
            regulation="PMLA/FEMA AML Screening",
            status="COMPLIANT",
            risk_level=RiskLevel.LOW,
            finding="No AML/FEMA red flag surfaced in current evidence set.",
            action_required="No additional action required.",
        )

    def _companies_act_check(self, research_findings: List[ResearchFinding]) -> RegulatoryCheck:
        related_party_keywords = ("related party", "cross guarantee", "inter-corporate")
        hits = [
            f
            for f in research_findings
            if any(k in (f.title + " " + f.description).lower() for k in related_party_keywords)
        ]
        if hits:
            return RegulatoryCheck(
                regulation="Companies Act Section 185/186",
                status="REVIEW",
                risk_level=RiskLevel.MEDIUM,
                finding="Related-party/cross-guarantee signal detected from external intelligence.",
                action_required="Validate board approvals and lending exposure limits.",
            )
        return RegulatoryCheck(
            regulation="Companies Act Section 185/186",
            status="COMPLIANT",
            risk_level=RiskLevel.LOW,
            finding="No related-party lending restriction trigger found.",
            action_required="No additional action required.",
        )

    @staticmethod
    def _aggregate_risk(checks: List[RegulatoryCheck]) -> RiskLevel:
        order = {
            RiskLevel.LOW: 1,
            RiskLevel.MEDIUM: 2,
            RiskLevel.HIGH: 3,
            RiskLevel.CRITICAL: 4,
        }
        max_level = RiskLevel.LOW
        for check in checks:
            if order[check.risk_level] > order[max_level]:
                max_level = check.risk_level
        return max_level
