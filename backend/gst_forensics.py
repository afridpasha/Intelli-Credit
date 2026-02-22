from typing import List, Dict, Any
from models import GSTData, BankStatement, GSTForensicFlag, RiskLevel

class GSTForensicsEngine:
    """
    The GST Forensics Engine - Cross-verification of GST data with bank statements
    This is the KILLER FEATURE that detects fraud patterns
    """
    
    def __init__(self):
        self.thresholds = {
            'circular_trading': 0.15,  # 15% variance threshold
            'tax_evasion': 0.15,
            'cash_economy': 0.40,  # 40% lower bank receipts
            'seasonal_anomaly': 0.30  # 30% spike in specific months
        }
    
    def analyze(
        self, 
        gst_data: List[GSTData], 
        bank_statements: List[BankStatement],
        financial_revenue: float = 0.0
    ) -> List[GSTForensicFlag]:
        """
        Perform comprehensive GST forensic analysis
        """
        flags = []
        
        if not gst_data or not bank_statements:
            return flags
        
        # Analysis 1: GSTR-1 vs Bank Receipts
        flags.extend(self._check_gst_bank_mismatch(gst_data, bank_statements))
        
        # Analysis 2: GSTR-3B vs GSTR-1 (Tax Evasion Signal)
        flags.extend(self._check_tax_evasion_signal(gst_data))
        
        # Analysis 3: GSTR-2A vs GSTR-3B (Input Tax Credit Fraud)
        flags.extend(self._check_itc_fraud(gst_data))
        
        # Analysis 4: ITR Revenue vs GSTR Turnover
        if financial_revenue > 0:
            flags.extend(self._check_revenue_mismatch(gst_data, financial_revenue))
        
        # Analysis 5: Seasonal Anomalies (Window Dressing)
        flags.extend(self._check_seasonal_anomalies(gst_data))
        
        return flags
    
    def _check_gst_bank_mismatch(
        self, 
        gst_data: List[GSTData], 
        bank_statements: List[BankStatement]
    ) -> List[GSTForensicFlag]:
        """Check if GST turnover matches bank receipts"""
        flags = []
        
        total_gst_turnover = sum(g.gstr1_turnover for g in gst_data)
        total_bank_receipts = sum(b.total_receipts for b in bank_statements)
        
        if total_gst_turnover == 0:
            return flags
        
        variance = (total_gst_turnover - total_bank_receipts) / total_gst_turnover
        
        if variance > self.thresholds['cash_economy']:
            flags.append(GSTForensicFlag(
                flag_type="CASH_ECONOMY_INDICATOR",
                severity=RiskLevel.HIGH,
                description=f"Bank receipts are {variance*100:.1f}% lower than GST turnover",
                evidence=f"GST Turnover: ₹{total_gst_turnover/10000000:.2f} Cr, Bank Receipts: ₹{total_bank_receipts/10000000:.2f} Cr",
                impact="Indicates significant cash transactions or revenue inflation",
                source="GSTR-1 vs Bank Statement Analysis"
            ))
        elif variance > 0.20:
            flags.append(GSTForensicFlag(
                flag_type="MODERATE_GST_BANK_MISMATCH",
                severity=RiskLevel.MEDIUM,
                description=f"Bank receipts are {variance*100:.1f}% lower than GST turnover",
                evidence=f"GST Turnover: ₹{total_gst_turnover/10000000:.2f} Cr, Bank Receipts: ₹{total_bank_receipts/10000000:.2f} Cr",
                impact="May indicate cash transactions or timing differences",
                source="GSTR-1 vs Bank Statement Analysis"
            ))
        
        return flags
    
    def _check_tax_evasion_signal(self, gst_data: List[GSTData]) -> List[GSTForensicFlag]:
        """Check if GSTR-1 significantly exceeds GSTR-3B (tax evasion)"""
        flags = []
        
        for gst in gst_data:
            if gst.gstr3b_turnover == 0:
                continue
            
            variance = (gst.gstr1_turnover - gst.gstr3b_turnover) / gst.gstr3b_turnover
            
            if variance > self.thresholds['tax_evasion']:
                flags.append(GSTForensicFlag(
                    flag_type="TAX_EVASION_SIGNAL",
                    severity=RiskLevel.CRITICAL,
                    description=f"GSTR-1 exceeds GSTR-3B by {variance*100:.1f}% in {gst.filing_period}",
                    evidence=f"GSTR-1: ₹{gst.gstr1_turnover/10000000:.2f} Cr, GSTR-3B: ₹{gst.gstr3b_turnover/10000000:.2f} Cr",
                    impact="Strong indicator of tax evasion - declaring sales but not paying tax",
                    source=f"GSTR-1 vs GSTR-3B Analysis - {gst.filing_period}"
                ))
        
        return flags
    
    def _check_itc_fraud(self, gst_data: List[GSTData]) -> List[GSTForensicFlag]:
        """Check for Input Tax Credit fraud patterns"""
        flags = []
        
        for gst in gst_data:
            if gst.gstr3b_turnover == 0:
                continue
            
            # Check if purchases (GSTR-2A) are unusually high compared to sales
            purchase_to_sales_ratio = gst.gstr2a_purchases / gst.gstr3b_turnover if gst.gstr3b_turnover > 0 else 0
            
            if purchase_to_sales_ratio > 1.5:  # Purchases > 150% of sales
                flags.append(GSTForensicFlag(
                    flag_type="CIRCULAR_TRADING_RISK",
                    severity=RiskLevel.HIGH,
                    description=f"Purchases are {purchase_to_sales_ratio*100:.1f}% of sales in {gst.filing_period}",
                    evidence=f"GSTR-2A Purchases: ₹{gst.gstr2a_purchases/10000000:.2f} Cr, GSTR-3B Sales: ₹{gst.gstr3b_turnover/10000000:.2f} Cr",
                    impact="May indicate circular trading or fake invoicing for ITC claims",
                    source=f"GSTR-2A vs GSTR-3B Analysis - {gst.filing_period}"
                ))
        
        return flags
    
    def _check_revenue_mismatch(
        self, 
        gst_data: List[GSTData], 
        financial_revenue: float
    ) -> List[GSTForensicFlag]:
        """Check if GST turnover matches audited financial statements"""
        flags = []
        
        total_gst_turnover = sum(g.gstr1_turnover for g in gst_data)
        
        if financial_revenue == 0:
            return flags
        
        variance = abs(total_gst_turnover - financial_revenue) / financial_revenue
        
        if variance > 0.10:  # More than 10% difference
            flags.append(GSTForensicFlag(
                flag_type="FINANCIAL_GST_MISMATCH",
                severity=RiskLevel.HIGH,
                description=f"GST turnover differs from audited revenue by {variance*100:.1f}%",
                evidence=f"GST Turnover: ₹{total_gst_turnover/10000000:.2f} Cr, Audited Revenue: ₹{financial_revenue/10000000:.2f} Cr",
                impact="Indicates discrepancies between GST filings and financial statements",
                source="GSTR vs Audited Financial Statements"
            ))
        
        return flags
    
    def _check_seasonal_anomalies(self, gst_data: List[GSTData]) -> List[GSTForensicFlag]:
        """Detect window dressing - unusual spikes in March"""
        flags = []
        
        if len(gst_data) < 3:
            return flags
        
        # Check for March spikes (window dressing)
        march_data = [g for g in gst_data if 'march' in g.filing_period.lower() or '-03-' in g.filing_period]
        other_data = [g for g in gst_data if g not in march_data]
        
        if march_data and other_data:
            avg_march = sum(g.gstr1_turnover for g in march_data) / len(march_data)
            avg_other = sum(g.gstr1_turnover for g in other_data) / len(other_data)
            
            if avg_other > 0:
                spike = (avg_march - avg_other) / avg_other
                
                if spike > self.thresholds['seasonal_anomaly']:
                    flags.append(GSTForensicFlag(
                        flag_type="SEASONAL_ANOMALY",
                        severity=RiskLevel.MEDIUM,
                        description=f"March revenue is {spike*100:.1f}% higher than average",
                        evidence=f"March Avg: ₹{avg_march/10000000:.2f} Cr, Other Months Avg: ₹{avg_other/10000000:.2f} Cr",
                        impact="May indicate window dressing or year-end revenue manipulation",
                        source="Seasonal Pattern Analysis"
                    ))
        
        return flags
    
    def generate_summary(self, flags: List[GSTForensicFlag]) -> Dict[str, Any]:
        """Generate executive summary of GST forensics"""
        if not flags:
            return {
                "status": "CLEAN",
                "message": "No significant GST anomalies detected",
                "risk_level": "LOW"
            }
        
        critical_count = sum(1 for f in flags if f.severity == RiskLevel.CRITICAL)
        high_count = sum(1 for f in flags if f.severity == RiskLevel.HIGH)
        
        if critical_count > 0:
            risk_level = "CRITICAL"
            message = f"Found {critical_count} critical GST red flags requiring immediate attention"
        elif high_count > 0:
            risk_level = "HIGH"
            message = f"Found {high_count} high-risk GST anomalies"
        else:
            risk_level = "MEDIUM"
            message = f"Found {len(flags)} GST anomalies requiring review"
        
        return {
            "status": "FLAGS_DETECTED",
            "message": message,
            "risk_level": risk_level,
            "total_flags": len(flags),
            "critical_flags": critical_count,
            "high_flags": high_count
        }
