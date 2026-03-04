import json
from typing import Any, Dict, List

import requests
import streamlit as st


API_BASE_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Intelli-Credit 3.0",
    page_icon="IC",
    layout="wide",
)

st.markdown(
    """
<style>
.main-title { font-size: 2.2rem; font-weight: 700; color: #0f172a; margin-bottom: 0.4rem; }
.subtle { color: #334155; }
.card { background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px; margin-bottom: 10px; }
.risk-high { color: #b91c1c; font-weight: 600; }
.risk-medium { color: #b45309; font-weight: 600; }
.risk-low { color: #15803d; font-weight: 600; }
</style>
""",
    unsafe_allow_html=True,
)

st.markdown('<div class="main-title">Intelli-Credit 3.0</div>', unsafe_allow_html=True)
st.caption(
    "Enhanced appraisal stack: GST forensics + deep bank analytics + regulatory intelligence + ML explainability."
)

page = st.sidebar.radio(
    "Module",
    [
        "Home",
        "Credit Appraisal",
        "GST Forensics",
        "Research Agent",
        "Blueprint Features",
    ],
)


def _format_severity(severity: str) -> str:
    lower = (severity or "").lower()
    css = "risk-low"
    if lower in {"high", "critical"}:
        css = "risk-high"
    elif lower == "medium":
        css = "risk-medium"
    return f"<span class='{css}'>{severity}</span>"


def _api_post(path: str, payload: Any) -> requests.Response:
    return requests.post(f"{API_BASE_URL}{path}", json=payload, timeout=60)


if page == "Home":
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            """
<div class="card">
<h4>Data Ingestor</h4>
<p class="subtle">GST-bank cross-verification, confidence scoring, multilingual extraction.</p>
</div>
""",
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            """
<div class="card">
<h4>Research + Regulatory</h4>
<p class="subtle">Promoter, sector, legal, and compliance intelligence in one stream.</p>
</div>
""",
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            """
<div class="card">
<h4>Scoring + Explainability</h4>
<p class="subtle">Five Cs + ML surrogate score with feature-level contributions.</p>
</div>
""",
            unsafe_allow_html=True,
        )
    st.info("Use Credit Appraisal to run the full end-to-end flow.")

elif page == "Credit Appraisal":
    st.subheader("Complete Credit Appraisal")
    with st.form("credit_appraisal_form"):
        st.markdown("### Company Profile")
        col1, col2, col3 = st.columns(3)
        with col1:
            company_name = st.text_input("Company Name", "Sharma Textiles Pvt Ltd")
            promoter_name = st.text_input("Promoter Name", "Rajesh Sharma")
            sector = st.selectbox(
                "Sector",
                ["Textile", "Manufacturing", "Infrastructure", "Pharma", "NBFC", "Services"],
            )
        with col2:
            requested_amount_cr = st.number_input("Requested Loan (INR Cr)", 1.0, 5000.0, 50.0)
            gstin = st.text_input("GSTIN", "27ABCDE1234F1Z5")
            cin = st.text_input("CIN", "U17110MH2010PTC123456")
        with col3:
            listed_entity = st.checkbox("Linked to listed entity", value=False)
            nic_code = st.text_input("NIC Code (optional)", "")
            geography = st.text_input("Geography", "Surat")

        st.markdown("### Financial Metrics")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            revenue_cr = st.number_input("Revenue (INR Cr)", 0.0, 100000.0, 120.0)
            ebitda_cr = st.number_input("EBITDA (INR Cr)", 0.0, 100000.0, 18.0)
        with col2:
            total_debt_cr = st.number_input("Total Debt (INR Cr)", 0.0, 100000.0, 45.0)
            net_worth_cr = st.number_input("Net Worth (INR Cr)", 0.0, 100000.0, 35.0)
        with col3:
            dscr = st.number_input("DSCR", 0.0, 10.0, 1.31, 0.01)
            interest_coverage = st.number_input("Interest Coverage", 0.0, 20.0, 2.5, 0.1)
        with col4:
            current_ratio = st.number_input("Current Ratio", 0.0, 10.0, 1.5, 0.1)
            reported_capacity_utilization = st.number_input(
                "Reported Capacity Utilization (%)", 0.0, 100.0, 82.0, 1.0
            )

        st.markdown("### GST and Bank Inputs")
        col1, col2, col3 = st.columns(3)
        with col1:
            gstr1_cr = st.number_input("GSTR-1 Turnover (INR Cr)", 0.0, 100000.0, 115.0)
            gstr3b_cr = st.number_input("GSTR-3B Turnover (INR Cr)", 0.0, 100000.0, 114.0)
            gstr9_cr = st.number_input("GSTR-9 Annual (INR Cr)", 0.0, 100000.0, 114.5)
        with col2:
            gstr2a_cr = st.number_input("GSTR-2A Purchases (INR Cr)", 0.0, 100000.0, 68.0)
            bank_receipts_cr = st.number_input("Bank Receipts (INR Cr)", 0.0, 100000.0, 110.0)
            bank_payments_cr = st.number_input("Bank Payments (INR Cr)", 0.0, 100000.0, 95.0)
        with col3:
            cheque_issued = st.number_input("Total Cheques Issued", 0, 10000, 250)
            cheque_returns = st.number_input("Cheque Returns", 0, 10000, 7)
            month_end_balance_cr = st.number_input("Month-end Balance (INR Cr)", 0.0, 5000.0, 6.0)

        st.markdown("### Site Visit and CIBIL")
        col1, col2 = st.columns(2)
        with col1:
            site_capacity = st.slider("Observed Site Capacity (%)", 0, 100, 40)
            equipment_condition = st.selectbox(
                "Equipment Condition",
                ["Excellent", "Good", "Moderate", "Poor"],
                index=2,
            )
            site_notes = st.text_area(
                "Site Notes",
                "Three out of eight machines running. Workers look tired. Old inventory pile in corner.",
            )
        with col2:
            voice_note = st.text_area(
                "Voice Note Transcript (placeholder for Whisper)",
                "Plant is running, maybe 3 out of 8 machines are on. Workers look tired.",
            )
            cibil_report_text = st.text_area(
                "CIBIL Report Text (optional)",
                "CMR Score: 6\nOverdue Amount: 0\nSuit Filed Cases: 0\nMax DPD: 15",
            )

        submitted = st.form_submit_button("Run Appraisal", use_container_width=True)

    if submitted:
        payload = {
            "company_profile": {
                "company_name": company_name,
                "promoter_name": promoter_name,
                "sector": sector,
                "gstin": gstin,
                "cin": cin,
                "nic_code": nic_code or None,
                "geography": geography or None,
                "listed_entity": listed_entity,
                "requested_loan_amount": requested_amount_cr * 10000000,
            },
            "gst_data": [
                {
                    "gstr1_turnover": gstr1_cr * 10000000,
                    "gstr3b_turnover": gstr3b_cr * 10000000,
                    "gstr2a_purchases": gstr2a_cr * 10000000,
                    "gstr9_annual": gstr9_cr * 10000000,
                    "filing_period": "FY 2023-24",
                    "confidence_score": 0.96,
                }
            ],
            "bank_statements": [
                {
                    "total_receipts": bank_receipts_cr * 10000000,
                    "total_payments": bank_payments_cr * 10000000,
                    "average_balance": (month_end_balance_cr * 0.6) * 10000000,
                    "month_end_balance": month_end_balance_cr * 10000000,
                    "total_cheques_issued": cheque_issued,
                    "cheque_returns": cheque_returns,
                    "period": "FY 2023-24",
                    "salary_credits_count": 120,
                    "emi_bounce_count": 1,
                    "round_cash_withdrawals": 0.5 * 10000000,
                    "confidence_score": 0.90,
                }
            ],
            "financial_statements": [
                {
                    "revenue": revenue_cr * 10000000,
                    "ebitda": ebitda_cr * 10000000,
                    "total_debt": total_debt_cr * 10000000,
                    "net_worth": net_worth_cr * 10000000,
                    "current_ratio": current_ratio,
                    "debt_equity_ratio": (total_debt_cr / net_worth_cr) if net_worth_cr > 0 else 0,
                    "dscr": dscr,
                    "interest_coverage": interest_coverage,
                    "reported_capacity_utilization": reported_capacity_utilization,
                    "year": "FY 2023-24",
                    "confidence_score": 0.92,
                }
            ],
            "site_visit": {
                "capacity_utilization": site_capacity,
                "equipment_condition": equipment_condition,
                "free_form_notes": site_notes,
            },
            "site_visit_voice_note": voice_note,
            "cibil_report_text": cibil_report_text or None,
        }

        try:
            with st.spinner("Running full appraisal pipeline..."):
                response = _api_post("/api/appraisal", payload)
            if response.status_code != 200:
                st.error(f"API error: {response.status_code} - {response.text}")
            else:
                result = response.json()
                rec = result["recommendation"]
                st.success("Appraisal complete.")

                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Decision", rec["decision"])
                with col2:
                    st.metric("Recommended Amount", f"INR {rec['recommended_amount']/10000000:.2f} Cr")
                with col3:
                    st.metric("Interest Rate", f"{rec['interest_rate']:.2f}%")
                with col4:
                    st.metric("Confidence", f"{result['confidence_score']*100:.1f}%")

                st.markdown("### Five Cs and ML")
                cols = st.columns(6)
                five = result["five_cs_score"]
                cols[0].metric("Character", f"{five['character_score']:.1f}")
                cols[1].metric("Capacity", f"{five['capacity_score']:.1f}")
                cols[2].metric("Capital", f"{five['capital_score']:.1f}")
                cols[3].metric("Collateral", f"{five['collateral_score']:.1f}")
                cols[4].metric("Conditions", f"{five['conditions_score']:.1f}")
                ml_score = result.get("ml_scoring", {}).get("score", 0.0)
                cols[5].metric("ML Score", f"{ml_score:.1f}")

                if result.get("ml_scoring", {}).get("top_feature_contributions"):
                    st.markdown("#### Top Feature Contributions")
                    st.table(result["ml_scoring"]["top_feature_contributions"])

                st.markdown("### GST Forensics")
                if result["gst_forensics"]:
                    for flag in result["gst_forensics"]:
                        st.markdown(
                            f"<div class='card'>{_format_severity(flag['severity'])} "
                            f"<b>{flag['flag_type']}</b><br/>{flag['description']}<br/>"
                            f"<small>{flag['source']}</small></div>",
                            unsafe_allow_html=True,
                        )
                else:
                    st.success("No significant GST flags.")

                st.markdown("### Bank Statement Deep Analytics")
                bank = result["bank_analytics"]
                cols = st.columns(4)
                cols[0].metric("Health Score", f"{bank['health_score']:.1f}")
                cols[1].metric("Inward/Outward", f"{bank['inward_outward_ratio']:.2f}")
                cols[2].metric("Cheque Return Rate", f"{bank['cheque_return_rate']*100:.2f}%")
                cols[3].metric("Month-end Spike", f"{bank['month_end_spike_ratio']:.2f}x")
                st.caption(bank["narrative"])
                if bank["signals"]:
                    st.table(bank["signals"])

                st.markdown("### Regulatory Assessment")
                reg = result["regulatory_assessment"]
                st.write(f"Overall risk: **{reg['overall_risk']}**")
                st.caption(reg["summary"])
                st.table(reg["checks"])

                if result.get("site_visit_insight"):
                    st.markdown("### Site Visit Insight")
                    st.json(result["site_visit_insight"])

                if result.get("cibil_snapshot"):
                    st.markdown("### CIBIL Snapshot")
                    st.json(result["cibil_snapshot"])

                st.markdown("### Source Confidence")
                st.table(result["source_confidence"])

                st.markdown("### Reasoning Chain")
                for step in rec["reasoning_chain"]:
                    with st.expander(step["step"]):
                        st.write(step["explanation"])
                        st.caption(f"Evidence: {step['evidence']}")
                        st.caption(f"Source: {step['source']} | Impact: {step['impact']}")

                st.markdown("### Key Conditions")
                for condition in rec["key_conditions"]:
                    st.write(f"- {condition}")

                st.markdown("### Raw Response")
                st.code(json.dumps(result, indent=2), language="json")
        except requests.exceptions.ConnectionError:
            st.error("Cannot connect to backend API at http://localhost:8000.")
            st.info("Run backend: `cd backend && python main.py`")

elif page == "GST Forensics":
    st.subheader("Standalone GST Forensics")
    c1, c2 = st.columns(2)
    with c1:
        gstr1 = st.number_input("GSTR-1 (INR Cr)", 0.0, 100000.0, 100.0)
        gstr3b = st.number_input("GSTR-3B (INR Cr)", 0.0, 100000.0, 85.0)
        gstr2a = st.number_input("GSTR-2A (INR Cr)", 0.0, 100000.0, 135.0)
    with c2:
        bank_receipts = st.number_input("Bank Receipts (INR Cr)", 0.0, 100000.0, 55.0)
        bank_payments = st.number_input("Bank Payments (INR Cr)", 0.0, 100000.0, 50.0)

    if st.button("Analyze GST", use_container_width=True):
        payload = {
            "gst_data": [
                {
                    "gstr1_turnover": gstr1 * 10000000,
                    "gstr3b_turnover": gstr3b * 10000000,
                    "gstr2a_purchases": gstr2a * 10000000,
                    "gstr9_annual": gstr1 * 10000000,
                    "filing_period": "FY 2023-24",
                }
            ],
            "bank_statements": [
                {
                    "total_receipts": bank_receipts * 10000000,
                    "total_payments": bank_payments * 10000000,
                    "period": "FY 2023-24",
                }
            ],
        }
        response = _api_post("/api/gst/forensics", payload)
        if response.status_code != 200:
            st.error(response.text)
        else:
            data = response.json()
            st.json(data)

elif page == "Research Agent":
    st.subheader("Standalone Research")
    company = st.text_input("Company", "XYZ Infrastructure Pvt Ltd")
    promoter = st.text_input("Promoter", "Vikram Malhotra")
    sector = st.text_input("Sector", "Infrastructure")
    if st.button("Run Research", use_container_width=True):
        try:
            response = requests.post(
                f"{API_BASE_URL}/api/research",
                params={"company_name": company, "promoter_name": promoter, "sector": sector},
                timeout=45,
            )
            if response.status_code != 200:
                st.error(response.text)
            else:
                data = response.json()
                st.write(data["summary"])
                st.table(data["findings"])
                st.table(data["timeline"])
        except requests.exceptions.ConnectionError:
            st.error("Backend API not reachable.")

elif page == "Blueprint Features":
    st.subheader("Enhanced Blueprint Coverage")
    checklist: List[Dict[str, str]] = [
        {"feature": "Deep GST cross-verification", "status": "Implemented"},
        {"feature": "Bank statement deep analytics", "status": "Implemented"},
        {"feature": "Regulatory intelligence checks", "status": "Implemented"},
        {"feature": "Confidence-weighted evidence", "status": "Implemented"},
        {"feature": "CIBIL parser integration", "status": "Implemented"},
        {"feature": "Voice-to-insight site visit parsing", "status": "Implemented (transcript path)"},
        {"feature": "ML score + feature contributions", "status": "Implemented (surrogate model)"},
        {"feature": "Multilingual document detection", "status": "Implemented"},
        {"feature": "Databricks medallion architecture docs", "status": "Added in project docs"},
    ]
    st.table(checklist)
