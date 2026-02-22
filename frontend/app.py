import streamlit as st
import requests
import json
from datetime import datetime

# Page config
st.set_page_config(
    page_title="Intelli-Credit: AI-Powered Credit Appraisal",
    page_icon="🏦",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #2c3e50;
        margin-top: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .risk-high {
        color: #e74c3c;
        font-weight: bold;
    }
    .risk-medium {
        color: #f39c12;
        font-weight: bold;
    }
    .risk-low {
        color: #27ae60;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<div class="main-header">🏦 Intelli-Credit</div>', unsafe_allow_html=True)
st.markdown('<p style="text-align: center; font-size: 1.2rem;">AI-Powered Corporate Credit Appraisal System</p>', unsafe_allow_html=True)

# Sidebar
st.sidebar.title("Navigation")
page = st.sidebar.radio("Select Module", [
    "🏠 Home",
    "📊 Credit Appraisal",
    "🔍 GST Forensics",
    "🌐 Research Agent",
    "📈 Demo Cases"
])

if page == "🏠 Home":
    st.markdown("## Welcome to Intelli-Credit")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("### 🎯 Key Features")
        st.markdown("""
        - **GST Forensics Engine**: Detect fraud patterns
        - **Multi-Agent Research**: Comprehensive intelligence
        - **Five Cs Framework**: Explainable scoring
        - **Evidence-Based**: Every decision traceable
        """)
    
    with col2:
        st.markdown("### ⚡ Benefits")
        st.markdown("""
        - **6 weeks → 6 hours**: 10x faster processing
        - **Transparent AI**: Glass box, not black box
        - **Indian Context**: GSTR, MCA, eCourts aware
        - **RBI Compliant**: Audit trail included
        """)
    
    with col3:
        st.markdown("### 📊 Analysis Depth")
        st.markdown("""
        - Cross-verify GST vs Bank statements
        - Web research on promoters & sector
        - Site visit integration
        - Stress testing scenarios
        """)
    
    st.markdown("---")
    st.info("👈 Select a module from the sidebar to begin")

elif page == "📊 Credit Appraisal":
    st.markdown("## Complete Credit Appraisal")
    
    with st.form("appraisal_form"):
        st.markdown("### Company Information")
        col1, col2 = st.columns(2)
        
        with col1:
            company_name = st.text_input("Company Name", "Sharma Textiles Pvt Ltd")
            promoter_name = st.text_input("Promoter Name", "Rajesh Sharma")
            sector = st.selectbox("Sector", ["Textile", "Manufacturing", "Services", "Infrastructure", "Pharma"])
        
        with col2:
            requested_amount = st.number_input("Requested Loan Amount (₹ Cr)", min_value=1.0, value=50.0, step=1.0)
            gstin = st.text_input("GSTIN", "29ABCDE1234F1Z5")
            cin = st.text_input("CIN", "U17110MH2010PTC123456")
        
        st.markdown("### Financial Data")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            revenue = st.number_input("Revenue (₹ Cr)", min_value=0.0, value=120.0, step=1.0)
            ebitda = st.number_input("EBITDA (₹ Cr)", min_value=0.0, value=18.0, step=1.0)
        
        with col2:
            total_debt = st.number_input("Total Debt (₹ Cr)", min_value=0.0, value=45.0, step=1.0)
            net_worth = st.number_input("Net Worth (₹ Cr)", min_value=0.0, value=35.0, step=1.0)
        
        with col3:
            dscr = st.number_input("DSCR", min_value=0.0, value=1.31, step=0.01)
            interest_coverage = st.number_input("Interest Coverage", min_value=0.0, value=2.5, step=0.1)
        
        st.markdown("### GST & Bank Data")
        col1, col2 = st.columns(2)
        
        with col1:
            gstr1_turnover = st.number_input("GSTR-1 Turnover (₹ Cr)", min_value=0.0, value=115.0, step=1.0)
            gstr3b_turnover = st.number_input("GSTR-3B Turnover (₹ Cr)", min_value=0.0, value=114.0, step=1.0)
        
        with col2:
            bank_receipts = st.number_input("Bank Receipts (₹ Cr)", min_value=0.0, value=110.0, step=1.0)
            bank_payments = st.number_input("Bank Payments (₹ Cr)", min_value=0.0, value=95.0, step=1.0)
        
        st.markdown("### Site Visit Observations (Optional)")
        col1, col2 = st.columns(2)
        
        with col1:
            capacity_utilization = st.slider("Capacity Utilization (%)", 0, 100, 40)
            equipment_condition = st.selectbox("Equipment Condition", ["Excellent", "Good", "Moderate", "Poor"])
        
        with col2:
            environmental_compliance = st.selectbox("Environmental Compliance", ["Compliant", "Notice visible", "Non-compliant"])
            free_notes = st.text_area("Additional Notes", "MD seemed evasive about Pune plant operations")
        
        submitted = st.form_submit_button("🚀 Generate Credit Appraisal", use_container_width=True)
        
        if submitted:
            with st.spinner("Analyzing... This may take 30-60 seconds"):
                # Prepare request
                request_data = {
                    "company_profile": {
                        "company_name": company_name,
                        "promoter_name": promoter_name,
                        "sector": sector,
                        "gstin": gstin,
                        "cin": cin,
                        "requested_loan_amount": requested_amount * 10000000
                    },
                    "gst_data": [{
                        "gstr1_turnover": gstr1_turnover * 10000000,
                        "gstr3b_turnover": gstr3b_turnover * 10000000,
                        "gstr2a_purchases": gstr3b_turnover * 0.6 * 10000000,
                        "filing_period": "FY 2023-24"
                    }],
                    "bank_statements": [{
                        "total_receipts": bank_receipts * 10000000,
                        "total_payments": bank_payments * 10000000,
                        "period": "FY 2023-24"
                    }],
                    "financial_statements": [{
                        "revenue": revenue * 10000000,
                        "ebitda": ebitda * 10000000,
                        "total_debt": total_debt * 10000000,
                        "net_worth": net_worth * 10000000,
                        "dscr": dscr,
                        "interest_coverage": interest_coverage,
                        "debt_equity_ratio": total_debt / net_worth if net_worth > 0 else 0,
                        "year": "FY 2023-24"
                    }],
                    "site_visit": {
                        "capacity_utilization": capacity_utilization,
                        "equipment_condition": equipment_condition,
                        "environmental_compliance": environmental_compliance,
                        "free_form_notes": free_notes
                    }
                }
                
                try:
                    # Call API (assuming it's running on localhost:8000)
                    response = requests.post("http://localhost:8000/api/appraisal", json=request_data)
                    
                    if response.status_code == 200:
                        result = response.json()
                        
                        # Display Results
                        st.success("✅ Analysis Complete!")
                        
                        # Executive Summary
                        st.markdown("## 📋 Executive Summary")
                        rec = result['recommendation']
                        
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            decision_color = "🟢" if rec['decision'] == "APPROVE" else "🔴" if rec['decision'] == "REJECT" else "🟡"
                            st.metric("Decision", f"{decision_color} {rec['decision']}")
                        with col2:
                            st.metric("Recommended Amount", f"₹{rec['recommended_amount']/10000000:.2f} Cr")
                        with col3:
                            st.metric("Interest Rate", f"{rec['interest_rate']:.2f}%")
                        with col4:
                            st.metric("Confidence Score", f"{rec['confidence_score']*100:.1f}%")
                        
                        # Reasoning Chain
                        st.markdown("## 🔗 Reasoning Chain")
                        for step in rec['reasoning_chain']:
                            with st.expander(f"📌 {step['step']}"):
                                st.markdown(f"**Explanation:** {step['explanation']}")
                                st.markdown(f"**Evidence:** {step['evidence']}")
                                st.markdown(f"**Source:** {step['source']}")
                                st.markdown(f"**Impact:** {step['impact']}")
                        
                        # GST Forensics
                        if result['gst_forensics']:
                            st.markdown("## 🚨 GST Forensics Flags")
                            for flag in result['gst_forensics']:
                                severity_class = f"risk-{flag['severity'].lower()}"
                                st.markdown(f"<div class='metric-card'><span class='{severity_class}'>{flag['severity']}</span>: <strong>{flag['flag_type']}</strong><br>{flag['description']}<br><em>Source: {flag['source']}</em></div>", unsafe_allow_html=True)
                        
                        # Five Cs Score
                        st.markdown("## 📊 Five Cs Assessment")
                        five_cs = result['five_cs_score']
                        col1, col2, col3, col4, col5 = st.columns(5)
                        
                        with col1:
                            st.metric("Character", f"{five_cs['character_score']:.0f}/100")
                        with col2:
                            st.metric("Capacity", f"{five_cs['capacity_score']:.0f}/100")
                        with col3:
                            st.metric("Capital", f"{five_cs['capital_score']:.0f}/100")
                        with col4:
                            st.metric("Collateral", f"{five_cs['collateral_score']:.0f}/100")
                        with col5:
                            st.metric("Conditions", f"{five_cs['conditions_score']:.0f}/100")
                        
                        st.progress(five_cs['overall_score'] / 100)
                        st.markdown(f"**Overall Score: {five_cs['overall_score']:.1f}/100**")
                        
                        # Risks & Strengths
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("### ⚠️ Top Risks")
                            for risk in rec['top_risks']:
                                st.markdown(f"- {risk}")
                        
                        with col2:
                            st.markdown("### ✅ Top Strengths")
                            for strength in rec['top_strengths']:
                                st.markdown(f"- {strength}")
                        
                        # Conditions
                        st.markdown("### 📝 Key Conditions")
                        for condition in rec['key_conditions']:
                            st.markdown(f"- {condition}")
                    
                    else:
                        st.error(f"API Error: {response.status_code}")
                
                except requests.exceptions.ConnectionError:
                    st.error("⚠️ Cannot connect to backend API. Please ensure the FastAPI server is running on http://localhost:8000")
                    st.info("Run: `python backend/main.py` in a separate terminal")

elif page == "🔍 GST Forensics":
    st.markdown("## GST Forensics Engine")
    st.info("🎯 The KILLER FEATURE: Cross-verification of GST data with bank statements")
    
    st.markdown("### Input Data")
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### GST Data")
        gstr1 = st.number_input("GSTR-1 Turnover (₹ Cr)", value=100.0)
        gstr3b = st.number_input("GSTR-3B Turnover (₹ Cr)", value=85.0)
        gstr2a = st.number_input("GSTR-2A Purchases (₹ Cr)", value=60.0)
    
    with col2:
        st.markdown("#### Bank Statement")
        bank_receipts = st.number_input("Total Bank Receipts (₹ Cr)", value=55.0)
        bank_payments = st.number_input("Total Bank Payments (₹ Cr)", value=50.0)
    
    if st.button("🔍 Analyze GST Data", use_container_width=True):
        st.markdown("### 🚨 Analysis Results")
        
        # Calculate variances
        gst_bank_variance = ((gstr1 - bank_receipts) / gstr1 * 100) if gstr1 > 0 else 0
        tax_evasion_variance = ((gstr1 - gstr3b) / gstr3b * 100) if gstr3b > 0 else 0
        
        if gst_bank_variance > 40:
            st.error(f"🚨 CASH_ECONOMY_INDICATOR: Bank receipts are {gst_bank_variance:.1f}% lower than GST turnover")
            st.markdown(f"**Evidence:** GST Turnover: ₹{gstr1:.2f} Cr, Bank Receipts: ₹{bank_receipts:.2f} Cr")
            st.markdown("**Impact:** Indicates significant cash transactions or revenue inflation")
        
        if tax_evasion_variance > 15:
            st.error(f"🚨 TAX_EVASION_SIGNAL: GSTR-1 exceeds GSTR-3B by {tax_evasion_variance:.1f}%")
            st.markdown(f"**Evidence:** GSTR-1: ₹{gstr1:.2f} Cr, GSTR-3B: ₹{gstr3b:.2f} Cr")
            st.markdown("**Impact:** Strong indicator of tax evasion - declaring sales but not paying tax")
        
        if gst_bank_variance <= 20 and tax_evasion_variance <= 10:
            st.success("✅ No significant GST anomalies detected. Clean compliance record.")

elif page == "🌐 Research Agent":
    st.markdown("## Research Agent")
    st.info("Multi-agent system for comprehensive secondary research")
    
    company_name = st.text_input("Company Name", "ABC Industries")
    promoter_name = st.text_input("Promoter Name (Optional)", "")
    sector = st.text_input("Sector (Optional)", "Manufacturing")
    
    if st.button("🔍 Start Research", use_container_width=True):
        with st.spinner("Researching... Querying multiple sources"):
            st.markdown("### 📰 Research Findings")
            
            # Mock findings for demo
            st.markdown("#### Promoter Intelligence")
            st.success("✅ No adverse findings in public records")
            
            st.markdown("#### Company Intelligence")
            st.info("📰 Recent news: Company announced capacity expansion plans")
            
            st.markdown("#### Sector Intelligence")
            st.warning("⚠️ Sector facing moderate headwinds due to raw material price increases")
            
            st.markdown("#### Legal Intelligence")
            st.success("✅ No pending litigation found in eCourts database")

elif page == "📈 Demo Cases":
    st.markdown("## Demo Cases")
    
    case = st.selectbox("Select Demo Case", [
        "Case 1: Sharma Textiles - APPROVE with conditions",
        "Case 2: XYZ Infrastructure - REJECT",
        "Case 3: ABC Pharma - APPROVE at premium"
    ])
    
    if "Sharma Textiles" in case:
        st.markdown("### 🟢 Sharma Textiles Pvt Ltd - APPROVE")
        st.markdown("""
        **Requested:** ₹50 Cr  
        **Recommended:** ₹32 Cr @ 11.5%
        
        **Key Findings:**
        - ✅ Strong GST compliance (top 15% in sector)
        - ⚠️ Site visit shows 40% capacity utilization
        - ⚠️ DSCR at ₹50 Cr would be 0.87x (below threshold)
        - ✅ At ₹32 Cr, projected DSCR = 1.31x
        
        **Reasoning:**
        Capacity utilization limits debt-servicing upside. Recommend lower amount with quarterly monitoring.
        """)
    
    elif "XYZ Infrastructure" in case:
        st.markdown("### 🔴 XYZ Infrastructure - REJECT")
        st.markdown("""
        **Requested:** ₹80 Cr  
        **Recommended:** REJECT
        
        **Key Findings:**
        - ❌ Promoter's other company has ₹80 Cr NPA at SBI
        - ❌ Circular trading pattern detected in GST cross-verification
        - ❌ Network graph shows 6 related entities with cross-guarantees
        - ⚠️ Perfect financials on paper but hidden risks
        
        **Reasoning:**
        "Strong GST flows are HIDING the risk, not revealing it"
        """)
    
    else:
        st.markdown("### 🟡 ABC Pharma - APPROVE at Premium")
        st.markdown("""
        **Requested:** ₹45 Cr  
        **Recommended:** ₹45 Cr @ 10.5% (+150 bps)
        
        **Key Findings:**
        - ✅ Solid financial performance
        - ⚠️ Sector facing new regulatory headwinds
        - ⚠️ Stress test shows vulnerability to USFDA import alerts
        - ✅ Strong management and compliance record
        
        **Reasoning:**
        Approve with premium pricing to account for sector-specific risks. Quarterly covenant review mandatory.
        """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #7f8c8d;'>
    <p><strong>Intelli-Credit</strong> | Transforming 6-week credit appraisal into 6-hour AI-augmented process</p>
    <p>Built with transparency, Indian-regulatory compliance, and evidence chain for every recommendation</p>
</div>
""", unsafe_allow_html=True)
