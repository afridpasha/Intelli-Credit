"""
Demo Data Generator for Three Showcase Companies
Generates realistic data for hackathon presentation
"""

def get_sharma_textiles_data():
    """Case 1: APPROVE with conditions - Capacity utilization issue"""
    return {
        "company_profile": {
            "company_name": "Sharma Textiles Pvt Ltd",
            "cin": "U17110MH2010PTC123456",
            "gstin": "27ABCDE1234F1Z5",
            "pan": "ABCDE1234F",
            "sector": "Textile",
            "listed_entity": False,
            "incorporation_date": "2010-03-15",
            "promoter_name": "Rajesh Sharma",
            "requested_loan_amount": 500000000  # 50 Cr
        },
        "gst_data": [
            {
                "gstr1_turnover": 1150000000,  # 115 Cr
                "gstr3b_turnover": 1140000000,  # 114 Cr
                "gstr2a_purchases": 680000000,  # 68 Cr
                "gstr9_annual": 1145000000,
                "filing_period": "FY 2023-24",
                "confidence_score": 0.95
            }
        ],
        "bank_statements": [
            {
                "total_receipts": 1100000000,  # 110 Cr
                "total_payments": 950000000,   # 95 Cr
                "average_balance": 25000000,   # 2.5 Cr
                "month_end_balance": 60000000, # 6 Cr
                "total_cheques_issued": 250,
                "cheque_returns": 7,
                "round_cash_withdrawals": 5000000,
                "salary_credits_count": 120,
                "emi_bounce_count": 1,
                "period": "FY 2023-24",
                "confidence_score": 0.95
            }
        ],
        "financial_statements": [
            {
                "revenue": 1200000000,  # 120 Cr
                "ebitda": 180000000,    # 18 Cr
                "net_profit": 90000000,  # 9 Cr
                "total_debt": 450000000,  # 45 Cr
                "net_worth": 350000000,   # 35 Cr
                "current_ratio": 1.5,
                "debt_equity_ratio": 1.29,
                "dscr": 1.31,
                "interest_coverage": 2.5,
                "reported_capacity_utilization": 82.0,
                "year": "FY 2023-24",
                "confidence_score": 0.95
            }
        ],
        "site_visit": {
            "capacity_utilization": 40.0,
            "equipment_condition": "Moderate deterioration",
            "workforce_morale": "Low - 3 workers interviewed",
            "inventory_quality": "Goods appear slow-moving",
            "environmental_compliance": "Compliant",
            "safety_standards": "Adequate",
            "free_form_notes": "MD seemed evasive when asked about the Pune plant. Didn't want to show us the 2nd building. Factory operating at significantly lower capacity than stated in financial projections."
        },
        "site_visit_voice_note": "Plant is running, maybe 3 out of 8 machines are on. Workers look tired.",
        "cibil_report_text": "CMR Score: 6\nOverdue Amount: 0\nSuit Filed Cases: 0\nMax DPD: 15"
    }

def get_xyz_infrastructure_data():
    """Case 2: REJECT - Hidden NPA, circular trading"""
    return {
        "company_profile": {
            "company_name": "XYZ Infrastructure Pvt Ltd",
            "cin": "U45200DL2015PTC234567",
            "gstin": "07XYZAB5678G1Z9",
            "pan": "XYZAB5678G",
            "sector": "Infrastructure",
            "listed_entity": False,
            "incorporation_date": "2015-06-20",
            "promoter_name": "Vikram Malhotra",
            "requested_loan_amount": 800000000  # 80 Cr
        },
        "gst_data": [
            {
                "gstr1_turnover": 2500000000,  # 250 Cr - Inflated
                "gstr3b_turnover": 2100000000,  # 210 Cr - Tax evasion signal
                "gstr2a_purchases": 3200000000,  # 320 Cr - Circular trading!
                "gstr9_annual": 2300000000,
                "filing_period": "FY 2023-24",
                "confidence_score": 0.85
            }
        ],
        "bank_statements": [
            {
                "total_receipts": 1400000000,  # 140 Cr - Much lower than GST!
                "total_payments": 1350000000,  # 135 Cr
                "average_balance": 15000000,   # 1.5 Cr
                "month_end_balance": 70000000, # 7 Cr
                "total_cheques_issued": 300,
                "cheque_returns": 40,
                "round_cash_withdrawals": 30000000,
                "salary_credits_count": 90,
                "emi_bounce_count": 4,
                "period": "FY 2023-24",
                "confidence_score": 0.90
            }
        ],
        "financial_statements": [
            {
                "revenue": 2200000000,  # 220 Cr
                "ebitda": 330000000,    # 33 Cr
                "net_profit": 110000000,  # 11 Cr
                "total_debt": 600000000,  # 60 Cr
                "net_worth": 400000000,   # 40 Cr
                "current_ratio": 1.8,
                "debt_equity_ratio": 1.5,
                "dscr": 1.8,
                "interest_coverage": 3.2,
                "reported_capacity_utilization": 88.0,
                "year": "FY 2023-24",
                "confidence_score": 0.80
            }
        ],
        "site_visit": {
            "capacity_utilization": 75.0,
            "equipment_condition": "Good",
            "workforce_morale": "Good",
            "inventory_quality": "Good",
            "environmental_compliance": "Compliant",
            "safety_standards": "Good",
            "free_form_notes": "Everything appears normal on surface. However, noticed multiple related party transactions in books. Promoter has 6 other companies in same business."
        },
        "site_visit_voice_note": "Operations look normal but there are frequent related-party movements.",
        "cibil_report_text": "CMR Score: 3\nOverdue Amount: 4.2 Cr\nSuit Filed Cases: 3\nMax DPD: 120"
    }

def get_abc_pharma_data():
    """Case 3: APPROVE at premium - Sector headwinds"""
    return {
        "company_profile": {
            "company_name": "ABC Pharmaceuticals Ltd",
            "cin": "U24230MH2008PLC345678",
            "gstin": "27ABCPH9012H1Z3",
            "pan": "ABCPH9012H",
            "sector": "Pharma",
            "listed_entity": True,
            "incorporation_date": "2008-09-10",
            "promoter_name": "Dr. Suresh Patel",
            "requested_loan_amount": 450000000  # 45 Cr
        },
        "gst_data": [
            {
                "gstr1_turnover": 850000000,  # 85 Cr
                "gstr3b_turnover": 845000000,  # 84.5 Cr
                "gstr2a_purchases": 500000000,  # 50 Cr
                "gstr9_annual": 847000000,
                "filing_period": "FY 2023-24",
                "confidence_score": 0.98
            }
        ],
        "bank_statements": [
            {
                "total_receipts": 830000000,  # 83 Cr
                "total_payments": 720000000,  # 72 Cr
                "average_balance": 45000000,  # 4.5 Cr
                "month_end_balance": 52000000,
                "total_cheques_issued": 180,
                "cheque_returns": 2,
                "round_cash_withdrawals": 2000000,
                "salary_credits_count": 220,
                "emi_bounce_count": 0,
                "period": "FY 2023-24",
                "confidence_score": 0.98
            }
        ],
        "financial_statements": [
            {
                "revenue": 900000000,   # 90 Cr
                "ebitda": 180000000,    # 18 Cr
                "net_profit": 90000000,  # 9 Cr
                "total_debt": 300000000,  # 30 Cr
                "net_worth": 500000000,   # 50 Cr
                "current_ratio": 2.1,
                "debt_equity_ratio": 0.6,
                "dscr": 2.2,
                "interest_coverage": 4.5,
                "reported_capacity_utilization": 86.0,
                "year": "FY 2023-24",
                "confidence_score": 0.98
            }
        ],
        "site_visit": {
            "capacity_utilization": 85.0,
            "equipment_condition": "Excellent",
            "workforce_morale": "High - well-trained staff",
            "inventory_quality": "Excellent - proper storage",
            "environmental_compliance": "Fully compliant with all certifications",
            "safety_standards": "Excellent - WHO GMP certified",
            "free_form_notes": "Well-managed facility with strong quality controls. However, company is heavily dependent on exports to US market. Any USFDA import alert would severely impact operations."
        },
        "site_visit_voice_note": "Facility is clean, well maintained, and running near full load.",
        "cibil_report_text": "CMR Score: 8\nOverdue Amount: 0\nSuit Filed Cases: 0\nMax DPD: 0"
    }

def get_all_demo_cases():
    """Get all three demo cases"""
    return {
        "sharma_textiles": get_sharma_textiles_data(),
        "xyz_infrastructure": get_xyz_infrastructure_data(),
        "abc_pharma": get_abc_pharma_data()
    }

if __name__ == "__main__":
    import json
    
    # Generate and save demo data
    demo_cases = get_all_demo_cases()
    
    for case_name, case_data in demo_cases.items():
        filename = f"demo_{case_name}.json"
        with open(filename, 'w') as f:
            json.dump(case_data, f, indent=2)
        print(f"✅ Generated {filename}")
    
    print("\n📊 Demo Data Summary:")
    print("\n1. Sharma Textiles - APPROVE with conditions")
    print("   - Requested: ₹50 Cr")
    print("   - Expected: ₹32 Cr @ 11.5%")
    print("   - Issue: Low capacity utilization (40%)")
    
    print("\n2. XYZ Infrastructure - REJECT")
    print("   - Requested: ₹80 Cr")
    print("   - Expected: REJECT")
    print("   - Issue: Circular trading, GST-Bank mismatch")
    
    print("\n3. ABC Pharma - APPROVE at premium")
    print("   - Requested: ₹45 Cr")
    print("   - Expected: ₹45 Cr @ 10.5%")
    print("   - Issue: Sector headwinds, USFDA risk")
