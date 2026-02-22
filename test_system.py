"""
Test Script for Intelli-Credit System
Run this to verify all components are working
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from models import GSTData, BankStatement, FinancialMetrics, SiteVisitObservation
from gst_forensics import GSTForensicsEngine
from research_agent import ResearchAgent
from recommendation_engine import RecommendationEngine

def test_gst_forensics():
    """Test GST Forensics Engine"""
    print("\n" + "="*60)
    print("🔍 Testing GST Forensics Engine")
    print("="*60)
    
    engine = GSTForensicsEngine()
    
    # Test data with anomalies
    gst_data = [
        GSTData(
            gstr1_turnover=1000000000,  # 100 Cr
            gstr3b_turnover=850000000,   # 85 Cr - Tax evasion signal!
            gstr2a_purchases=600000000,
            filing_period="FY 2023-24"
        )
    ]
    
    bank_statements = [
        BankStatement(
            total_receipts=550000000,  # 55 Cr - Cash economy indicator!
            total_payments=500000000,
            period="FY 2023-24"
        )
    ]
    
    flags = engine.analyze(gst_data, bank_statements, financial_revenue=950000000)
    
    print(f"\n✅ Analysis Complete: Found {len(flags)} flags")
    for flag in flags:
        print(f"\n🚨 {flag.flag_type} ({flag.severity})")
        print(f"   {flag.description}")
        print(f"   Evidence: {flag.evidence}")
    
    summary = engine.generate_summary(flags)
    print(f"\n📊 Summary: {summary['message']}")
    print(f"   Risk Level: {summary['risk_level']}")
    
    return len(flags) > 0

def test_research_agent():
    """Test Research Agent"""
    print("\n" + "="*60)
    print("🌐 Testing Research Agent")
    print("="*60)
    
    agent = ResearchAgent()
    
    findings = agent.research_company(
        company_name="Test Industries Ltd",
        promoter_name="John Doe",
        sector="Manufacturing"
    )
    
    print(f"\n✅ Research Complete: Found {len(findings)} findings")
    
    for finding in findings[:3]:  # Show first 3
        print(f"\n📰 {finding.category.upper()}: {finding.title}")
        print(f"   Sentiment: {finding.sentiment}")
        print(f"   Source: {finding.source}")
    
    return len(findings) > 0

def test_recommendation_engine():
    """Test Recommendation Engine"""
    print("\n" + "="*60)
    print("🎯 Testing Recommendation Engine")
    print("="*60)
    
    engine = RecommendationEngine()
    
    # Sample financial data
    financial_data = [
        FinancialMetrics(
            revenue=1200000000,
            ebitda=180000000,
            net_profit=90000000,
            total_debt=450000000,
            net_worth=350000000,
            debt_equity_ratio=1.29,
            dscr=1.31,
            interest_coverage=2.5,
            year="FY 2023-24"
        )
    ]
    
    site_visit = SiteVisitObservation(
        capacity_utilization=40.0,
        equipment_condition="Moderate",
        free_form_notes="Low capacity utilization observed"
    )
    
    five_cs, recommendation = engine.generate_recommendation(
        financial_data=financial_data,
        gst_flags=[],
        research_findings=[],
        site_visit=site_visit,
        requested_amount=500000000  # 50 Cr
    )
    
    print(f"\n✅ Recommendation Generated")
    print(f"\n📊 Five Cs Overall Score: {five_cs.overall_score:.1f}/100")
    print(f"   - Character: {five_cs.character_score:.1f}")
    print(f"   - Capacity: {five_cs.capacity_score:.1f}")
    print(f"   - Capital: {five_cs.capital_score:.1f}")
    print(f"   - Collateral: {five_cs.collateral_score:.1f}")
    print(f"   - Conditions: {five_cs.conditions_score:.1f}")
    
    print(f"\n💰 Credit Decision:")
    print(f"   Decision: {recommendation.decision}")
    print(f"   Requested: ₹{recommendation.requested_amount/10000000:.2f} Cr")
    print(f"   Recommended: ₹{recommendation.recommended_amount/10000000:.2f} Cr")
    print(f"   Interest Rate: {recommendation.interest_rate:.2f}%")
    print(f"   Risk Premium: {recommendation.risk_premium:.2f}%")
    
    print(f"\n🔗 Reasoning Chain:")
    for i, step in enumerate(recommendation.reasoning_chain, 1):
        print(f"   {i}. {step.step}")
        print(f"      {step.explanation}")
    
    return recommendation.decision is not None

def test_complete_workflow():
    """Test complete end-to-end workflow"""
    print("\n" + "="*60)
    print("🚀 Testing Complete Workflow")
    print("="*60)
    
    # Initialize all engines
    gst_engine = GSTForensicsEngine()
    research_agent = ResearchAgent()
    rec_engine = RecommendationEngine()
    
    # Prepare data
    gst_data = [GSTData(
        gstr1_turnover=1150000000,
        gstr3b_turnover=1140000000,
        gstr2a_purchases=680000000,
        filing_period="FY 2023-24"
    )]
    
    bank_statements = [BankStatement(
        total_receipts=1100000000,
        total_payments=950000000,
        period="FY 2023-24"
    )]
    
    financial_data = [FinancialMetrics(
        revenue=1200000000,
        ebitda=180000000,
        total_debt=450000000,
        net_worth=350000000,
        dscr=1.31,
        interest_coverage=2.5,
        debt_equity_ratio=1.29,
        year="FY 2023-24"
    )]
    
    site_visit = SiteVisitObservation(
        capacity_utilization=40.0,
        equipment_condition="Moderate"
    )
    
    # Run analysis
    print("\n1️⃣ Running GST Forensics...")
    gst_flags = gst_engine.analyze(gst_data, bank_statements, 1200000000)
    print(f"   Found {len(gst_flags)} GST flags")
    
    print("\n2️⃣ Running Research Agent...")
    findings = research_agent.research_company("Sharma Textiles", "Rajesh Sharma", "Textile")
    print(f"   Found {len(findings)} research findings")
    
    print("\n3️⃣ Generating Recommendation...")
    five_cs, recommendation = rec_engine.generate_recommendation(
        financial_data, gst_flags, findings, site_visit, 500000000
    )
    print(f"   Decision: {recommendation.decision}")
    print(f"   Amount: ₹{recommendation.recommended_amount/10000000:.2f} Cr")
    print(f"   Rate: {recommendation.interest_rate:.2f}%")
    
    print("\n✅ Complete workflow executed successfully!")
    return True

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("🧪 INTELLI-CREDIT SYSTEM TEST SUITE")
    print("="*60)
    
    results = {
        "GST Forensics": False,
        "Research Agent": False,
        "Recommendation Engine": False,
        "Complete Workflow": False
    }
    
    try:
        results["GST Forensics"] = test_gst_forensics()
    except Exception as e:
        print(f"\n❌ GST Forensics Test Failed: {e}")
    
    try:
        results["Research Agent"] = test_research_agent()
    except Exception as e:
        print(f"\n❌ Research Agent Test Failed: {e}")
    
    try:
        results["Recommendation Engine"] = test_recommendation_engine()
    except Exception as e:
        print(f"\n❌ Recommendation Engine Test Failed: {e}")
    
    try:
        results["Complete Workflow"] = test_complete_workflow()
    except Exception as e:
        print(f"\n❌ Complete Workflow Test Failed: {e}")
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    total_passed = sum(results.values())
    total_tests = len(results)
    
    print(f"\n🎯 Overall: {total_passed}/{total_tests} tests passed")
    
    if total_passed == total_tests:
        print("\n🎉 All systems operational! Ready for demo.")
    else:
        print("\n⚠️ Some tests failed. Please check the errors above.")

if __name__ == "__main__":
    main()
