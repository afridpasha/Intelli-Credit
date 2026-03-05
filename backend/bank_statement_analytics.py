from typing import List, Optional

from models import (
    BankAnalyticsResult,
    BankAnalyticsSignal,
    BankStatement,
    GSTData,
    RiskLevel,
)


class BankStatementAnalyticsEngine:
    """
    Deep analytics for bank statements aligned with the enhanced blueprint:
    cheque return behavior, window-dressing signals, cash-flow quality, and
    GST-vs-bank reconciliation support.
    """

    def __init__(self):
        self.thresholds = {
            "inward_outward_low": 0.95,
            "inward_outward_very_low": 0.80,
            "cheque_return_medium": 0.03,
            "cheque_return_high": 0.08,
            "month_end_spike_medium": 1.50,
            "month_end_spike_high": 2.00,
            "round_cash_medium": 0.08,
            "round_cash_high": 0.15,
            "gst_bank_gap_medium": 0.20,
            "gst_bank_gap_high": 0.30,
            "nach_dependency_medium": 0.15,
            "nach_dependency_high": 0.30,
        }

    def analyze(
        self,
        bank_statements: List[BankStatement],
        gst_data: Optional[List[GSTData]] = None,
    ) -> BankAnalyticsResult:
        if not bank_statements:
            return BankAnalyticsResult(
                health_score=0.0,
                narrative="No bank statement data available for analysis.",
            )

        total_receipts = sum(max(0.0, b.total_receipts) for b in bank_statements)
        total_payments = sum(max(0.0, b.total_payments) for b in bank_statements)
        inward_outward_ratio = (
            total_receipts / total_payments if total_payments > 0 else 0.0
        )

        total_cheques = sum(max(0, b.total_cheques_issued) for b in bank_statements)
        cheque_returns = sum(max(0, b.cheque_returns) for b in bank_statements)
        cheque_return_rate = (
            cheque_returns / total_cheques if total_cheques > 0 else 0.0
        )

        avg_balance = self._safe_avg(
            [b.average_balance for b in bank_statements if b.average_balance > 0]
        )
        avg_month_end = self._safe_avg(
            [b.month_end_balance for b in bank_statements if b.month_end_balance > 0]
        )
        month_end_spike_ratio = (
            avg_month_end / avg_balance if avg_balance > 0 else 1.0
        )

        avg_salary_credits = self._safe_avg(
            [float(b.salary_credits_count) for b in bank_statements]
        )
        salary_stability_score = min(100.0, max(0.0, avg_salary_credits * 2.0))

        round_cash_total = sum(max(0.0, b.round_cash_withdrawals) for b in bank_statements)
        round_cash_ratio = round_cash_total / total_receipts if total_receipts > 0 else 0.0

        total_emi_bounces = sum(max(0, b.emi_bounce_count) for b in bank_statements)
        total_nach_mandates = sum(max(0, b.nach_mandate_count) for b in bank_statements)
        total_transactions = sum(max(0, b.transaction_count) for b in bank_statements)
        nach_dependency_ratio = (
            total_nach_mandates / total_transactions if total_transactions > 0 else 0.0
        )

        signals: List[BankAnalyticsSignal] = []

        # Cash-flow quality.
        if inward_outward_ratio < self.thresholds["inward_outward_very_low"]:
            signals.append(
                self._signal(
                    "CASH_FLOW_STRESS",
                    RiskLevel.HIGH,
                    inward_outward_ratio,
                    self.thresholds["inward_outward_very_low"],
                    "Inward/outward ratio is critically low, indicating cash burn pressure.",
                )
            )
        elif inward_outward_ratio < self.thresholds["inward_outward_low"]:
            signals.append(
                self._signal(
                    "CASH_FLOW_STRESS",
                    RiskLevel.MEDIUM,
                    inward_outward_ratio,
                    self.thresholds["inward_outward_low"],
                    "Inward/outward ratio is below healthy range.",
                )
            )

        # Cheque return rate.
        if cheque_return_rate > self.thresholds["cheque_return_high"]:
            signals.append(
                self._signal(
                    "CHEQUE_RETURN_HIGH",
                    RiskLevel.HIGH,
                    cheque_return_rate,
                    self.thresholds["cheque_return_high"],
                    "Cheque return rate is above 8%, a strong early-warning signal.",
                )
            )
        elif cheque_return_rate > self.thresholds["cheque_return_medium"]:
            signals.append(
                self._signal(
                    "CHEQUE_RETURN_ELEVATED",
                    RiskLevel.MEDIUM,
                    cheque_return_rate,
                    self.thresholds["cheque_return_medium"],
                    "Cheque return rate is elevated (>3%).",
                )
            )

        # Month-end spikes (window dressing proxy).
        if month_end_spike_ratio > self.thresholds["month_end_spike_high"]:
            signals.append(
                self._signal(
                    "WINDOW_DRESSING_PATTERN",
                    RiskLevel.HIGH,
                    month_end_spike_ratio,
                    self.thresholds["month_end_spike_high"],
                    "Month-end balances are disproportionately high vs average balance.",
                )
            )
        elif month_end_spike_ratio > self.thresholds["month_end_spike_medium"]:
            signals.append(
                self._signal(
                    "WINDOW_DRESSING_PATTERN",
                    RiskLevel.MEDIUM,
                    month_end_spike_ratio,
                    self.thresholds["month_end_spike_medium"],
                    "Month-end balances show moderate spike vs monthly average.",
                )
            )

        # Large round-number cash withdrawals.
        if round_cash_ratio > self.thresholds["round_cash_high"]:
            signals.append(
                self._signal(
                    "ROUND_CASH_WITHDRAWALS",
                    RiskLevel.HIGH,
                    round_cash_ratio,
                    self.thresholds["round_cash_high"],
                    "High proportion of round-number cash withdrawals detected.",
                )
            )
        elif round_cash_ratio > self.thresholds["round_cash_medium"]:
            signals.append(
                self._signal(
                    "ROUND_CASH_WITHDRAWALS",
                    RiskLevel.MEDIUM,
                    round_cash_ratio,
                    self.thresholds["round_cash_medium"],
                    "Moderate round-number cash withdrawal pattern detected.",
                )
            )

        # EMI behavior.
        if total_emi_bounces > 0:
            severity = RiskLevel.HIGH if total_emi_bounces >= 3 else RiskLevel.MEDIUM
            signals.append(
                self._signal(
                    "EMI_BOUNCE_ALERT",
                    severity,
                    float(total_emi_bounces),
                    0.0,
                    "EMI bounce events indicate debt-servicing irregularity.",
                )
            )

        # NACH dependency.
        if nach_dependency_ratio > self.thresholds["nach_dependency_high"]:
            signals.append(
                self._signal(
                    "NACH_DEPENDENCY_HIGH",
                    RiskLevel.HIGH,
                    nach_dependency_ratio,
                    self.thresholds["nach_dependency_high"],
                    "High share of NACH debit mandates in transaction mix.",
                )
            )
        elif nach_dependency_ratio > self.thresholds["nach_dependency_medium"]:
            signals.append(
                self._signal(
                    "NACH_DEPENDENCY_ELEVATED",
                    RiskLevel.MEDIUM,
                    nach_dependency_ratio,
                    self.thresholds["nach_dependency_medium"],
                    "Elevated NACH debit dependence observed.",
                )
            )

        # GST vs bank receipts alignment for cross-verification.
        if gst_data:
            total_gst_turnover = sum(max(0.0, g.gstr1_turnover) for g in gst_data)
            if total_gst_turnover > 0:
                gap = max(0.0, (total_gst_turnover - total_receipts) / total_gst_turnover)
                if gap > self.thresholds["gst_bank_gap_high"]:
                    signals.append(
                        self._signal(
                            "GST_BANK_GAP",
                            RiskLevel.HIGH,
                            gap,
                            self.thresholds["gst_bank_gap_high"],
                            "GST turnover materially exceeds bank receipts.",
                        )
                    )
                elif gap > self.thresholds["gst_bank_gap_medium"]:
                    signals.append(
                        self._signal(
                            "GST_BANK_GAP",
                            RiskLevel.MEDIUM,
                            gap,
                            self.thresholds["gst_bank_gap_medium"],
                            "Moderate GST-vs-bank mismatch observed.",
                        )
                    )

        health_score = self._health_score(signals)
        narrative = self._narrative(health_score, signals)

        return BankAnalyticsResult(
            health_score=health_score,
            inward_outward_ratio=round(inward_outward_ratio, 4),
            cheque_return_rate=round(cheque_return_rate, 4),
            month_end_spike_ratio=round(month_end_spike_ratio, 4),
            salary_stability_score=round(salary_stability_score, 2),
            nach_dependency_ratio=round(nach_dependency_ratio, 4),
            signals=signals,
            narrative=narrative,
        )

    def _signal(
        self,
        signal_type: str,
        severity: RiskLevel,
        value: float,
        threshold: float,
        description: str,
    ) -> BankAnalyticsSignal:
        return BankAnalyticsSignal(
            signal_type=signal_type,
            severity=severity,
            value=round(value, 4),
            threshold=round(threshold, 4),
            description=description,
        )

    def _health_score(self, signals: List[BankAnalyticsSignal]) -> float:
        score = 100.0
        for signal in signals:
            if signal.severity == RiskLevel.HIGH:
                score -= 18.0
            elif signal.severity == RiskLevel.MEDIUM:
                score -= 10.0
            elif signal.severity == RiskLevel.CRITICAL:
                score -= 30.0
            else:
                score -= 4.0
        return max(0.0, min(100.0, score))

    def _narrative(self, health_score: float, signals: List[BankAnalyticsSignal]) -> str:
        if not signals:
            return "Bank statement analytics show stable cash flow behavior with no major anomalies."
        high_signals = [s for s in signals if s.severity in (RiskLevel.HIGH, RiskLevel.CRITICAL)]
        if health_score < 50:
            return (
                f"Bank health is weak (score {health_score:.1f}). "
                f"{len(high_signals)} high-risk signals require immediate scrutiny."
            )
        return (
            f"Bank health is moderate (score {health_score:.1f}) with "
            f"{len(signals)} tracked signals."
        )

    @staticmethod
    def _safe_avg(values: List[float]) -> float:
        if not values:
            return 0.0
        return sum(values) / len(values)
