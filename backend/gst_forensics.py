from typing import Any, Dict, List

from models import BankStatement, GSTData, GSTForensicFlag, RiskLevel


class GSTForensicsEngine:
    """
    GST Forensics Engine:
    Cross-verifies GST declarations with bank flows and audited financials.
    """

    def __init__(self):
        self.thresholds = {
            "tax_evasion_gap": 0.10,  # GSTR-1 vs GSTR-3B
            "cash_economy_gap": 0.30,  # GST turnover vs bank receipts
            "moderate_bank_gap": 0.20,
            "circular_trading_ratio_high": 1.50,  # GSTR-2A / GSTR-3B
            "circular_trading_ratio_medium": 1.30,
            "financial_mismatch_gap": 0.10,  # GST vs audited revenue
            "gstr9_recon_gap": 0.10,  # GSTR-9 vs GSTR-1
            "seasonal_anomaly_spike": 0.30,
        }

    def analyze(
        self,
        gst_data: List[GSTData],
        bank_statements: List[BankStatement],
        financial_revenue: float = 0.0,
    ) -> List[GSTForensicFlag]:
        flags: List[GSTForensicFlag] = []
        if not gst_data:
            return flags

        if bank_statements:
            flags.extend(self._check_gst_bank_mismatch(gst_data, bank_statements))

        flags.extend(self._check_tax_evasion_signal(gst_data))
        flags.extend(self._check_itc_fraud(gst_data))
        flags.extend(self._check_gstr9_reconciliation(gst_data))

        if financial_revenue > 0:
            flags.extend(self._check_revenue_mismatch(gst_data, financial_revenue))

        flags.extend(self._check_seasonal_anomalies(gst_data))
        return flags

    def _check_gst_bank_mismatch(
        self,
        gst_data: List[GSTData],
        bank_statements: List[BankStatement],
    ) -> List[GSTForensicFlag]:
        flags: List[GSTForensicFlag] = []
        total_gst_turnover = sum(g.gstr1_turnover for g in gst_data)
        total_bank_receipts = sum(b.total_receipts for b in bank_statements)
        if total_gst_turnover <= 0:
            return flags

        variance = (total_gst_turnover - total_bank_receipts) / total_gst_turnover
        if variance > self.thresholds["cash_economy_gap"]:
            flags.append(
                GSTForensicFlag(
                    flag_type="CASH_ECONOMY_INDICATOR",
                    severity=RiskLevel.HIGH,
                    description=f"Bank receipts are {variance*100:.1f}% lower than GST turnover.",
                    evidence=(
                        f"GST Turnover: INR {total_gst_turnover/10000000:.2f} Cr, "
                        f"Bank Receipts: INR {total_bank_receipts/10000000:.2f} Cr"
                    ),
                    impact="Possible cash-economy leakage or revenue inflation.",
                    source="GSTR-1 vs Bank Statement Analysis",
                    confidence_score=0.95,
                )
            )
        elif variance > self.thresholds["moderate_bank_gap"]:
            flags.append(
                GSTForensicFlag(
                    flag_type="MODERATE_GST_BANK_MISMATCH",
                    severity=RiskLevel.MEDIUM,
                    description=f"Bank receipts are {variance*100:.1f}% lower than GST turnover.",
                    evidence=(
                        f"GST Turnover: INR {total_gst_turnover/10000000:.2f} Cr, "
                        f"Bank Receipts: INR {total_bank_receipts/10000000:.2f} Cr"
                    ),
                    impact="Moderate GST-bank timing/collection mismatch.",
                    source="GSTR-1 vs Bank Statement Analysis",
                    confidence_score=0.90,
                )
            )
        return flags

    def _check_tax_evasion_signal(self, gst_data: List[GSTData]) -> List[GSTForensicFlag]:
        flags: List[GSTForensicFlag] = []
        for gst in gst_data:
            if gst.gstr3b_turnover <= 0:
                continue
            variance = (gst.gstr1_turnover - gst.gstr3b_turnover) / gst.gstr3b_turnover
            if variance > self.thresholds["tax_evasion_gap"]:
                severity = RiskLevel.CRITICAL if variance > 0.20 else RiskLevel.HIGH
                flags.append(
                    GSTForensicFlag(
                        flag_type="TAX_EVASION_SIGNAL",
                        severity=severity,
                        description=(
                            f"GSTR-1 exceeds GSTR-3B by {variance*100:.1f}% "
                            f"in {gst.filing_period}."
                        ),
                        evidence=(
                            f"GSTR-1: INR {gst.gstr1_turnover/10000000:.2f} Cr, "
                            f"GSTR-3B: INR {gst.gstr3b_turnover/10000000:.2f} Cr"
                        ),
                        impact="Potential tax underpayment vs declared sales.",
                        source=f"GSTR-1 vs GSTR-3B - {gst.filing_period}",
                        confidence_score=0.95,
                    )
                )
        return flags

    def _check_itc_fraud(self, gst_data: List[GSTData]) -> List[GSTForensicFlag]:
        flags: List[GSTForensicFlag] = []
        for gst in gst_data:
            if gst.gstr3b_turnover <= 0:
                continue
            purchase_to_sales_ratio = gst.gstr2a_purchases / gst.gstr3b_turnover
            if purchase_to_sales_ratio > self.thresholds["circular_trading_ratio_high"]:
                flags.append(
                    GSTForensicFlag(
                        flag_type="CIRCULAR_TRADING_RISK",
                        severity=RiskLevel.HIGH,
                        description=(
                            f"Purchases are {purchase_to_sales_ratio*100:.1f}% of reported sales "
                            f"in {gst.filing_period}."
                        ),
                        evidence=(
                            f"GSTR-2A Purchases: INR {gst.gstr2a_purchases/10000000:.2f} Cr, "
                            f"GSTR-3B Sales: INR {gst.gstr3b_turnover/10000000:.2f} Cr"
                        ),
                        impact="Possible circular trading/fake invoicing for ITC claims.",
                        source=f"GSTR-2A vs GSTR-3B - {gst.filing_period}",
                        confidence_score=0.90,
                    )
                )
            elif purchase_to_sales_ratio > self.thresholds["circular_trading_ratio_medium"]:
                flags.append(
                    GSTForensicFlag(
                        flag_type="ITC_STRESS_PATTERN",
                        severity=RiskLevel.MEDIUM,
                        description=(
                            f"Purchases are {purchase_to_sales_ratio*100:.1f}% of reported sales "
                            f"in {gst.filing_period}."
                        ),
                        evidence=(
                            f"GSTR-2A Purchases: INR {gst.gstr2a_purchases/10000000:.2f} Cr, "
                            f"GSTR-3B Sales: INR {gst.gstr3b_turnover/10000000:.2f} Cr"
                        ),
                        impact="Elevated ITC dependence; validate supplier invoice quality.",
                        source=f"GSTR-2A vs GSTR-3B - {gst.filing_period}",
                        confidence_score=0.85,
                    )
                )
        return flags

    def _check_revenue_mismatch(
        self,
        gst_data: List[GSTData],
        financial_revenue: float,
    ) -> List[GSTForensicFlag]:
        flags: List[GSTForensicFlag] = []
        if financial_revenue <= 0:
            return flags

        total_gst_turnover = sum(g.gstr1_turnover for g in gst_data)
        variance = abs(total_gst_turnover - financial_revenue) / financial_revenue
        if variance > self.thresholds["financial_mismatch_gap"]:
            flags.append(
                GSTForensicFlag(
                    flag_type="FINANCIAL_GST_MISMATCH",
                    severity=RiskLevel.HIGH,
                    description=(
                        f"GST turnover differs from audited revenue by {variance*100:.1f}%."
                    ),
                    evidence=(
                        f"GST Turnover: INR {total_gst_turnover/10000000:.2f} Cr, "
                        f"Audited Revenue: INR {financial_revenue/10000000:.2f} Cr"
                    ),
                    impact="Potential reporting inconsistency between tax and financial books.",
                    source="GSTR vs Audited Financial Statements",
                    confidence_score=0.88,
                )
            )
        return flags

    def _check_gstr9_reconciliation(self, gst_data: List[GSTData]) -> List[GSTForensicFlag]:
        flags: List[GSTForensicFlag] = []
        for gst in gst_data:
            if gst.gstr9_annual <= 0 or gst.gstr1_turnover <= 0:
                continue
            variance = abs(gst.gstr9_annual - gst.gstr1_turnover) / gst.gstr1_turnover
            if variance > self.thresholds["gstr9_recon_gap"]:
                flags.append(
                    GSTForensicFlag(
                        flag_type="GSTR9_RECON_MISMATCH",
                        severity=RiskLevel.MEDIUM,
                        description=(
                            f"GSTR-9 annual turnover differs from GSTR-1 by {variance*100:.1f}% "
                            f"in {gst.filing_period}."
                        ),
                        evidence=(
                            f"GSTR-1: INR {gst.gstr1_turnover/10000000:.2f} Cr, "
                            f"GSTR-9: INR {gst.gstr9_annual/10000000:.2f} Cr"
                        ),
                        impact="Annual GST return reconciliation variance.",
                        source=f"GSTR-9 Reconciliation - {gst.filing_period}",
                        confidence_score=0.85,
                    )
                )
        return flags

    def _check_seasonal_anomalies(self, gst_data: List[GSTData]) -> List[GSTForensicFlag]:
        flags: List[GSTForensicFlag] = []
        if len(gst_data) < 3:
            return flags

        march_data = [
            item
            for item in gst_data
            if "march" in item.filing_period.lower() or "-03-" in item.filing_period
        ]
        other_data = [item for item in gst_data if item not in march_data]
        if not march_data or not other_data:
            return flags

        avg_march = sum(item.gstr1_turnover for item in march_data) / len(march_data)
        avg_other = sum(item.gstr1_turnover for item in other_data) / len(other_data)
        if avg_other <= 0:
            return flags

        spike = (avg_march - avg_other) / avg_other
        if spike > self.thresholds["seasonal_anomaly_spike"]:
            flags.append(
                GSTForensicFlag(
                    flag_type="SEASONAL_ANOMALY",
                    severity=RiskLevel.MEDIUM,
                    description=f"March revenue is {spike*100:.1f}% higher than non-March average.",
                    evidence=(
                        f"March Avg: INR {avg_march/10000000:.2f} Cr, "
                        f"Other Months Avg: INR {avg_other/10000000:.2f} Cr"
                    ),
                    impact="Possible year-end window dressing pattern.",
                    source="Seasonal Pattern Analysis",
                    confidence_score=0.80,
                )
            )
        return flags

    def generate_summary(self, flags: List[GSTForensicFlag]) -> Dict[str, Any]:
        if not flags:
            return {
                "status": "CLEAN",
                "message": "No significant GST anomalies detected.",
                "risk_level": "LOW",
            }

        critical_count = sum(1 for flag in flags if flag.severity == RiskLevel.CRITICAL)
        high_count = sum(1 for flag in flags if flag.severity == RiskLevel.HIGH)

        if critical_count > 0:
            risk_level = "CRITICAL"
            message = f"Found {critical_count} critical GST red flags requiring immediate attention."
        elif high_count > 0:
            risk_level = "HIGH"
            message = f"Found {high_count} high-risk GST anomalies."
        else:
            risk_level = "MEDIUM"
            message = f"Found {len(flags)} GST anomalies requiring review."

        return {
            "status": "FLAGS_DETECTED",
            "message": message,
            "risk_level": risk_level,
            "total_flags": len(flags),
            "critical_flags": critical_count,
            "high_flags": high_count,
        }
