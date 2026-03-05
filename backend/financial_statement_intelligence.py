import re
from typing import Any, Dict, List, Optional

from models import FinancialIntelligenceResult, FinancialMetrics


class FinancialStatementIntelligenceEngine:
    """
    Sub-task 1D:
    - 50+ ratio framework
    - Ind AS vs IGAAP detection
    - Auditor qualification extraction
    - Depreciation policy change detection
    """

    def analyze(
        self,
        financial_data: List[FinancialMetrics],
        raw_text: str = "",
        supplemental_fields: Optional[Dict[str, float]] = None,
    ) -> FinancialIntelligenceResult:
        latest = financial_data[-1] if financial_data else FinancialMetrics(year="UNKNOWN")
        fields = self._build_field_map(latest, supplemental_fields or {})
        ratios = self._compute_ratio_catalog(fields)
        accounting_standard = self._detect_accounting_standard(raw_text)
        auditor_flags = self._extract_auditor_qualifications(raw_text)
        depreciation_flags = self._extract_depreciation_policy_flags(raw_text)
        risk_flags = self._build_financial_risk_flags(latest, auditor_flags, depreciation_flags)

        coverage = len([name for name, value in ratios.items() if value is not None])
        return FinancialIntelligenceResult(
            ratio_catalog=ratios,
            ratio_coverage_count=coverage,
            accounting_standard=accounting_standard,
            auditor_qualifications=auditor_flags,
            depreciation_policy_flags=depreciation_flags,
            red_flags=risk_flags,
        )

    def _build_field_map(
        self, latest: FinancialMetrics, supplemental: Dict[str, float]
    ) -> Dict[str, float]:
        defaults = {
            "revenue": latest.revenue,
            "ebitda": latest.ebitda,
            "net_profit": latest.net_profit,
            "total_debt": latest.total_debt,
            "net_worth": latest.net_worth,
            "current_assets": supplemental.get("current_assets", 0.0),
            "current_liabilities": supplemental.get("current_liabilities", 0.0),
            "inventory": supplemental.get("inventory", 0.0),
            "cash": supplemental.get("cash", 0.0),
            "receivables": supplemental.get("receivables", 0.0),
            "payables": supplemental.get("payables", 0.0),
            "total_assets": supplemental.get("total_assets", 0.0),
            "fixed_assets": supplemental.get("fixed_assets", 0.0),
            "equity": supplemental.get("equity", latest.net_worth),
            "interest_expense": supplemental.get("interest_expense", 0.0),
            "depreciation": supplemental.get("depreciation", 0.0),
            "cogs": supplemental.get("cogs", 0.0),
            "operating_expense": supplemental.get("operating_expense", 0.0),
            "cash_flow_operations": supplemental.get("cash_flow_operations", 0.0),
            "cash_flow_financing": supplemental.get("cash_flow_financing", 0.0),
            "cash_flow_investing": supplemental.get("cash_flow_investing", 0.0),
            "working_capital": supplemental.get("working_capital", 0.0),
            "capex": supplemental.get("capex", 0.0),
            "tax_expense": supplemental.get("tax_expense", 0.0),
            "ebit": supplemental.get(
                "ebit",
                latest.ebitda + max(0.0, supplemental.get("depreciation", 0.0)),
            ),
            "retained_earnings": supplemental.get("retained_earnings", 0.0),
            "market_value_equity": supplemental.get("market_value_equity", 0.0),
            "sales_growth": supplemental.get("sales_growth", 0.0),
            "asset_turnover_input": supplemental.get("asset_turnover_input", 0.0),
            "debt_service": supplemental.get("debt_service", 0.0),
            "principal_repayment": supplemental.get("principal_repayment", 0.0),
        }
        return defaults

    def _compute_ratio_catalog(self, f: Dict[str, float]) -> Dict[str, Optional[float]]:
        # 50+ metrics catalog (values are None when denominator is unavailable).
        return {
            # Liquidity (1-10)
            "current_ratio": self._safe_div(f["current_assets"], f["current_liabilities"]),
            "quick_ratio": self._safe_div(
                f["current_assets"] - f["inventory"], f["current_liabilities"]
            ),
            "cash_ratio": self._safe_div(f["cash"], f["current_liabilities"]),
            "working_capital_ratio": self._safe_div(f["working_capital"], f["revenue"]),
            "receivables_to_sales": self._safe_div(f["receivables"], f["revenue"]),
            "payables_to_cogs": self._safe_div(f["payables"], f["cogs"]),
            "inventory_to_sales": self._safe_div(f["inventory"], f["revenue"]),
            "cash_conversion_proxy": self._safe_div(
                f["receivables"] + f["inventory"] - f["payables"], f["revenue"]
            ),
            "operating_cash_ratio": self._safe_div(
                f["cash_flow_operations"], f["current_liabilities"]
            ),
            "defensive_interval_ratio": self._safe_div(
                f["cash"] + f["receivables"], f["operating_expense"]
            ),
            # Profitability (11-20)
            "gross_margin": self._safe_div(f["revenue"] - f["cogs"], f["revenue"]),
            "ebitda_margin": self._safe_div(f["ebitda"], f["revenue"]),
            "ebit_margin": self._safe_div(f["ebit"], f["revenue"]),
            "net_margin": self._safe_div(f["net_profit"], f["revenue"]),
            "roa": self._safe_div(f["net_profit"], f["total_assets"]),
            "roe": self._safe_div(f["net_profit"], f["equity"]),
            "roce": self._safe_div(
                f["ebit"], f["equity"] + f["total_debt"] - f["cash"]
            ),
            "operating_profit_ratio": self._safe_div(
                f["ebitda"] - f["depreciation"], f["revenue"]
            ),
            "tax_burden_ratio": self._safe_div(f["net_profit"], f["ebit"]),
            "interest_burden_ratio": self._safe_div(f["ebit"], f["ebitda"]),
            # Leverage/Solvency (21-30)
            "debt_to_equity": self._safe_div(f["total_debt"], f["equity"]),
            "debt_to_assets": self._safe_div(f["total_debt"], f["total_assets"]),
            "equity_multiplier": self._safe_div(f["total_assets"], f["equity"]),
            "interest_coverage": self._safe_div(f["ebit"], f["interest_expense"]),
            "ebitda_interest_coverage": self._safe_div(f["ebitda"], f["interest_expense"]),
            "debt_service_coverage": self._safe_div(
                f["ebitda"], f["interest_expense"] + f["principal_repayment"]
            ),
            "net_debt_to_ebitda": self._safe_div(
                f["total_debt"] - f["cash"], f["ebitda"]
            ),
            "debt_to_cashflow": self._safe_div(f["total_debt"], f["cash_flow_operations"]),
            "financial_leverage_index": self._safe_ratio_of_ratios(
                self._safe_div(f["net_profit"], f["equity"]),
                self._safe_div(f["net_profit"], f["total_assets"]),
            ),
            "capitalization_ratio": self._safe_div(
                f["total_debt"], f["total_debt"] + f["equity"]
            ),
            # Efficiency (31-40)
            "asset_turnover": self._safe_div(f["revenue"], f["total_assets"]),
            "fixed_asset_turnover": self._safe_div(f["revenue"], f["fixed_assets"]),
            "working_capital_turnover": self._safe_div(f["revenue"], f["working_capital"]),
            "receivable_days_proxy": self._safe_div(f["receivables"] * 365, f["revenue"]),
            "payable_days_proxy": self._safe_div(f["payables"] * 365, f["cogs"]),
            "inventory_days_proxy": self._safe_div(f["inventory"] * 365, f["cogs"]),
            "cash_flow_to_sales": self._safe_div(f["cash_flow_operations"], f["revenue"]),
            "capex_to_sales": self._safe_div(f["capex"], f["revenue"]),
            "depreciation_to_fixed_assets": self._safe_div(
                f["depreciation"], f["fixed_assets"]
            ),
            "opex_ratio": self._safe_div(f["operating_expense"], f["revenue"]),
            # Growth/Market/Resilience (41-55)
            "sales_growth_rate": f["sales_growth"] or None,
            "retained_earnings_to_assets": self._safe_div(
                f["retained_earnings"], f["total_assets"]
            ),
            "market_to_book": self._safe_div(f["market_value_equity"], f["equity"]),
            "cashflow_coverage_total_debt": self._safe_div(
                f["cash_flow_operations"], f["total_debt"]
            ),
            "financing_to_operations_cashflow": self._safe_div(
                f["cash_flow_financing"], f["cash_flow_operations"]
            ),
            "investing_to_operations_cashflow": self._safe_div(
                f["cash_flow_investing"], f["cash_flow_operations"]
            ),
            "debt_to_revenue": self._safe_div(f["total_debt"], f["revenue"]),
            "net_profit_to_debt": self._safe_div(f["net_profit"], f["total_debt"]),
            "ebitda_to_debt": self._safe_div(f["ebitda"], f["total_debt"]),
            "equity_to_assets": self._safe_div(f["equity"], f["total_assets"]),
            "cash_to_total_assets": self._safe_div(f["cash"], f["total_assets"]),
            "cfo_to_ebitda": self._safe_div(f["cash_flow_operations"], f["ebitda"]),
            "cfo_to_interest": self._safe_div(f["cash_flow_operations"], f["interest_expense"]),
            "depreciation_to_sales": self._safe_div(f["depreciation"], f["revenue"]),
            "tax_to_pbt": self._safe_div(f["tax_expense"], f["ebit"]),
        }

    def _detect_accounting_standard(self, text: str) -> str:
        lowered = (text or "").lower()
        if "ind as" in lowered or "ind-as" in lowered:
            return "IND_AS"
        if "igaap" in lowered or "indian gaap" in lowered or "as 1" in lowered:
            return "IGAAP"
        return "UNKNOWN"

    def _extract_auditor_qualifications(self, text: str) -> List[str]:
        lowered = (text or "").lower()
        patterns = [
            "qualified opinion",
            "adverse opinion",
            "disclaimer of opinion",
            "material uncertainty",
            "going concern",
            "emphasis of matter",
            "internal financial controls not adequate",
            "non-compliance with",
        ]
        findings: List[str] = []
        for pattern in patterns:
            if pattern in lowered:
                findings.append(pattern)
        return findings

    def _extract_depreciation_policy_flags(self, text: str) -> List[str]:
        content = text or ""
        lowered = content.lower()
        flags: List[str] = []
        signals = [
            r"change in depreciation method",
            r"useful life .* revised",
            r"depreciation policy .* changed",
            r"written down value .* straight line",
            r"straight line .* written down value",
        ]
        for pattern in signals:
            if re.search(pattern, lowered):
                flags.append(pattern)
        return flags

    def _build_financial_risk_flags(
        self,
        latest: FinancialMetrics,
        auditor_flags: List[str],
        depreciation_flags: List[str],
    ) -> List[str]:
        flags: List[str] = []
        if latest.dscr and latest.dscr < 1.2:
            flags.append(f"Low DSCR ({latest.dscr:.2f}x) below underwriting comfort.")
        if latest.debt_equity_ratio and latest.debt_equity_ratio > 3.0:
            flags.append(f"High leverage with debt-equity ratio {latest.debt_equity_ratio:.2f}.")
        if auditor_flags:
            flags.append(
                f"Auditor qualification signals detected: {', '.join(auditor_flags[:3])}."
            )
        if depreciation_flags:
            flags.append("Depreciation policy change detected; normalize comparability before approval.")
        return flags

    @staticmethod
    def _safe_div(numerator: float, denominator: float) -> Optional[float]:
        if denominator is None or abs(denominator) < 1e-9:
            return None
        return round(numerator / denominator, 6)

    @staticmethod
    def _safe_ratio_of_ratios(
        numerator_ratio: Optional[float], denominator_ratio: Optional[float]
    ) -> Optional[float]:
        if numerator_ratio is None or denominator_ratio is None:
            return None
        if abs(denominator_ratio) < 1e-9:
            return None
        return round(numerator_ratio / denominator_ratio, 6)
