"""
System Test Script for Intelli-Credit 3.0
Validates core intelligence modules in isolation and as an integrated flow.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from bank_statement_analytics import BankStatementAnalyticsEngine
from cibil_parser import CIBILParser
from confidence_engine import ConfidenceEngine
from gst_forensics import GSTForensicsEngine
from ingestor_agent import IngestorAgent
from ml_scorer import MLScoringEngine
from models import (
    Agent1IngestionRequest,
    BankStatement,
    CompanyProfile,
    CreditAppraisalRequest,
    FinancialMetrics,
    GSTData,
    SiteVisitObservation,
)
from recommendation_engine import RecommendationEngine
from regulatory_intelligence import RegulatoryIntelligenceEngine
from research_agent import ResearchAgent
from site_visit_intelligence import SiteVisitIntelligenceEngine


def _sample_input():
    gst_data = [
        GSTData(
            gstr1_turnover=1_150_000_000,
            gstr3b_turnover=1_020_000_000,
            gstr2a_purchases=1_600_000_000,
            gstr9_annual=1_000_000_000,
            filing_period="FY 2023-24",
            confidence_score=0.95,
        )
    ]
    bank_statements = [
        BankStatement(
            total_receipts=700_000_000,
            total_payments=820_000_000,
            average_balance=25_000_000,
            month_end_balance=65_000_000,
            total_cheques_issued=240,
            cheque_returns=18,
            round_cash_withdrawals=32_000_000,
            salary_credits_count=110,
            emi_bounce_count=2,
            period="FY 2023-24",
            confidence_score=0.9,
        )
    ]
    financial_data = [
        FinancialMetrics(
            revenue=1_200_000_000,
            ebitda=180_000_000,
            total_debt=450_000_000,
            net_worth=350_000_000,
            current_ratio=1.5,
            debt_equity_ratio=1.29,
            dscr=1.31,
            interest_coverage=2.5,
            reported_capacity_utilization=82.0,
            year="FY 2023-24",
            confidence_score=0.92,
        )
    ]
    site_visit = SiteVisitObservation(
        capacity_utilization=40.0,
        equipment_condition="Moderate",
        free_form_notes="Three out of eight machines are running. Workers look tired.",
    )
    return gst_data, bank_statements, financial_data, site_visit


def test_gst_forensics():
    print("\n" + "=" * 60)
    print("Testing GST Forensics")
    print("=" * 60)
    engine = GSTForensicsEngine()
    gst_data, bank_statements, financial_data, _ = _sample_input()
    flags = engine.analyze(gst_data, bank_statements, financial_data[-1].revenue)
    print(f"Flags detected: {len(flags)}")
    for flag in flags:
        print(f"- {flag.flag_type}: {flag.severity}")
    return len(flags) >= 2


def test_bank_analytics():
    print("\n" + "=" * 60)
    print("Testing Bank Statement Deep Analytics")
    print("=" * 60)
    engine = BankStatementAnalyticsEngine()
    gst_data, bank_statements, _, _ = _sample_input()
    result = engine.analyze(bank_statements, gst_data)
    print(f"Health score: {result.health_score:.1f}")
    print(f"Signals: {len(result.signals)}")
    return result.health_score < 80 and len(result.signals) > 0


def test_research_and_regulatory():
    print("\n" + "=" * 60)
    print("Testing Research + Regulatory Intelligence")
    print("=" * 60)
    agent = ResearchAgent()
    reg_engine = RegulatoryIntelligenceEngine()
    findings = agent.research_company(
        company_name="XYZ Infrastructure Pvt Ltd",
        promoter_name="Vikram Malhotra",
        sector="Infrastructure",
    )
    assessment = reg_engine.assess(
        company_profile=CompanyProfile(
            company_name="XYZ Infrastructure Pvt Ltd",
            promoter_name="Vikram Malhotra",
            sector="Infrastructure",
            listed_entity=False,
        ),
        financial_data=_sample_input()[2],
        research_findings=findings,
    )
    print(f"Findings: {len(findings)} | Regulatory risk: {assessment.overall_risk}")
    return len(findings) > 0 and assessment.overall_risk is not None


def test_cibil_parser():
    print("\n" + "=" * 60)
    print("Testing CIBIL Parser")
    print("=" * 60)
    parser = CIBILParser()
    snapshot = parser.parse(
        "CMR Score: 3\nOverdue Amount: 4.2 Cr\nSuit Filed Cases: 2\nMax DPD: 120"
    )
    print(
        f"CMR: {snapshot.cmr_score}, Overdue: {snapshot.overdue_amount}, "
        f"Suits: {snapshot.suit_filed_count}"
    )
    return snapshot.cmr_score == 3 and snapshot.suit_filed_count == 2


def test_recommendation_engine():
    print("\n" + "=" * 60)
    print("Testing Recommendation Engine (Five Cs + ML)")
    print("=" * 60)
    gst_data, bank_statements, financial_data, site_visit = _sample_input()

    gst_engine = GSTForensicsEngine()
    bank_engine = BankStatementAnalyticsEngine()
    research_agent = ResearchAgent()
    reg_engine = RegulatoryIntelligenceEngine()
    site_engine = SiteVisitIntelligenceEngine()
    ml_engine = MLScoringEngine()
    rec_engine = RecommendationEngine()

    gst_flags = gst_engine.analyze(gst_data, bank_statements, financial_data[-1].revenue)
    bank_result = bank_engine.analyze(bank_statements, gst_data)
    findings = research_agent.research_company(
        company_name="Sharma Textiles Pvt Ltd",
        promoter_name="Rajesh Sharma",
        sector="Textile",
    )
    regulatory = reg_engine.assess(
        CompanyProfile(
            company_name="Sharma Textiles Pvt Ltd",
            promoter_name="Rajesh Sharma",
            sector="Textile",
        ),
        financial_data,
        findings,
    )
    site_insight = site_engine.analyze(
        "Plant is running, maybe 3 out of 8 machines are on. Workers look tired.",
        site_visit,
        financial_data,
    )
    cibil = CIBILParser().parse("CMR Score: 6\nSuit Filed Cases: 0\nMax DPD: 15")
    ml_result = ml_engine.score(
        financial_data=financial_data,
        gst_flags=gst_flags,
        bank_analytics=bank_result,
        research_findings=findings,
        regulatory_assessment=regulatory,
        cibil_snapshot=cibil,
        site_visit_insight=site_insight,
    )

    five_cs, recommendation = rec_engine.generate_recommendation(
        financial_data=financial_data,
        gst_flags=gst_flags,
        research_findings=findings,
        site_visit=site_visit,
        requested_amount=500_000_000,
        bank_analytics=bank_result,
        ml_scoring=ml_result,
        regulatory_assessment=regulatory,
        cibil_snapshot=cibil,
        site_visit_insight=site_insight,
    )
    print(f"Five Cs: {five_cs.overall_score:.1f} | ML: {ml_result.score:.1f}")
    print(
        f"Decision: {recommendation.decision} | Amount: "
        f"{recommendation.recommended_amount/10000000:.2f} Cr"
    )
    return recommendation.decision is not None and len(recommendation.reasoning_chain) > 0


def test_confidence_engine():
    print("\n" + "=" * 60)
    print("Testing Confidence Weighting")
    print("=" * 60)
    engine = ConfidenceEngine()
    gst_data, bank_statements, financial_data, site_visit = _sample_input()
    request = CreditAppraisalRequest(
        company_profile=CompanyProfile(
            company_name="Confidence Test Pvt Ltd",
            promoter_name="Test Promoter",
            sector="Manufacturing",
            requested_loan_amount=100_000_000,
        ),
        gst_data=gst_data,
        bank_statements=bank_statements,
        financial_statements=financial_data,
        site_visit=site_visit,
        site_visit_voice_note="Workers look tired; only half machines running.",
    )
    findings = ResearchAgent().research_company("Confidence Test Pvt Ltd", "Test Promoter", "Manufacturing")
    scores = engine.assess(request=request, research_findings=findings)
    aggregate = engine.aggregate(scores)
    print(f"Source scores: {len(scores)} | Aggregate: {aggregate:.3f}")
    return len(scores) >= 5 and aggregate > 0


def test_agent1_ingestor():
    print("\n" + "=" * 60)
    print("Testing Agent 1 Ingestor Pipeline")
    print("=" * 60)
    gst_data, bank_statements, financial_data, site_visit = _sample_input()
    agent = IngestorAgent()

    request = Agent1IngestionRequest(
        company_profile=CompanyProfile(
            company_name="Sharma Textiles Pvt Ltd",
            promoter_name="Rajesh Sharma",
            gstin="27ABCDE1234F1Z5",
            cin="U17110MH2010PTC123456",
            pan="ABCDE1234F",
            sector="Textile",
            requested_loan_amount=500_000_000,
        ),
        gst_data=gst_data,
        bank_statements=bank_statements,
        financial_statements=financial_data,
        site_visit=site_visit,
        site_visit_voice_note="Plant is running; 3 out of 8 machines are active.",
        cibil_report_text="CMR Score: 6\nSuit Filed Cases: 0\nMax DPD: 15",
        uploaded_documents=[],
        use_live_gst=False,
        use_live_cibil=False,
        use_live_mca=False,
        use_live_ecourts=False,
        persist_to_databricks=False,
    )

    result = agent.run(request)
    print(f"Application ID: {result.application_id}")
    print(f"GST flags: {len(result.gst_forensics)} | Warnings: {len(result.warnings)}")
    return (
        bool(result.application_id)
        and result.bank_analytics is not None
        and result.financial_intelligence is not None
    )


def main():
    print("\n" + "=" * 60)
    print("INTELLI-CREDIT 3.0 SYSTEM TEST SUITE")
    print("=" * 60)

    tests = {
        "GST Forensics": test_gst_forensics,
        "Bank Analytics": test_bank_analytics,
        "Research + Regulatory": test_research_and_regulatory,
        "CIBIL Parser": test_cibil_parser,
        "Recommendation Engine": test_recommendation_engine,
        "Confidence Engine": test_confidence_engine,
        "Agent 1 Ingestor": test_agent1_ingestor,
    }

    results = {}
    for name, test_fn in tests.items():
        try:
            results[name] = bool(test_fn())
        except Exception as exc:
            print(f"Test failed: {name} -> {exc}")
            results[name] = False

    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    for name, passed in results.items():
        status = "PASS" if passed else "FAIL"
        print(f"{status} - {name}")

    passed_count = sum(1 for value in results.values() if value)
    total = len(results)
    print(f"\nOverall: {passed_count}/{total} tests passed")

    if passed_count == total:
        print("All systems operational.")
    else:
        print("Some tests failed. Review output above.")


if __name__ == "__main__":
    main()
