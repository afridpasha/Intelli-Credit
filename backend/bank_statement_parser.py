import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from document_parser import DocumentParser


class BankStatementParser:
    """
    Sub-task 1C parser for Indian bank statements.
    Supports PDF/CSV/XLSX and detects 20+ Indian bank header/signature styles.
    """

    BANK_SIGNATURES = {
        "HDFC": r"hdfc bank",
        "ICICI": r"icici bank",
        "SBI": r"state bank of india|sbi",
        "AXIS": r"axis bank",
        "KOTAK": r"kotak mahindra",
        "PNB": r"punjab national bank|pnb",
        "BOB": r"bank of baroda",
        "CANARA": r"canara bank",
        "UNION": r"union bank of india",
        "IDFC": r"idfc first",
        "INDUSIND": r"indusind",
        "YES": r"yes bank",
        "FEDERAL": r"federal bank",
        "RBL": r"rbl bank",
        "SOUTH_INDIAN": r"south indian bank",
        "BANK_OF_INDIA": r"bank of india",
        "IOB": r"indian overseas bank|iob",
        "CENTRAL_BANK": r"central bank of india",
        "UCO": r"uco bank",
        "IDBI": r"idbi bank",
        "AU_SFB": r"au small finance bank",
        "BANDHAN": r"bandhan bank",
    }

    DATE_PATTERNS = [
        r"\d{2}[-/]\d{2}[-/]\d{4}",
        r"\d{2}[-/][A-Za-z]{3}[-/]\d{2,4}",
        r"\d{4}[-/]\d{2}[-/]\d{2}",
    ]

    def __init__(self):
        self.document_parser = DocumentParser()

    def parse(self, file_path: str) -> Dict[str, Any]:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Bank statement file not found: {file_path}")

        suffix = path.suffix.lower()
        if suffix == ".pdf":
            parsed = self.document_parser.parse_pdf(file_path)
            transactions = self._extract_transactions_from_pdf(parsed)
            bank_name = self._detect_bank_name(parsed.get("text", ""))
        elif suffix in {".csv", ".txt"}:
            df = pd.read_csv(file_path)
            transactions = self._extract_transactions_from_dataframe(df)
            bank_name = self._detect_bank_name(" ".join(df.columns))
        elif suffix in {".xls", ".xlsx"}:
            df = pd.read_excel(file_path)
            transactions = self._extract_transactions_from_dataframe(df)
            bank_name = self._detect_bank_name(" ".join(df.columns))
        else:
            raise ValueError(f"Unsupported bank statement format: {suffix}")

        summary = self._summarize(transactions)
        summary["bank_name"] = bank_name
        summary["transaction_count"] = len(transactions)
        summary["transactions"] = transactions
        return summary

    def _extract_transactions_from_pdf(self, parsed: Dict[str, Any]) -> List[Dict[str, Any]]:
        tables = parsed.get("tables", []) or []
        transactions: List[Dict[str, Any]] = []

        # Table-first extraction
        for table in tables:
            if not table:
                continue
            for row in table:
                if not row or len(row) < 2:
                    continue
                normalized = [str(cell or "").strip() for cell in row]
                date_value = self._find_date_in_row(normalized)
                debit = self._find_numeric_candidate(normalized, hint="debit")
                credit = self._find_numeric_candidate(normalized, hint="credit")
                balance = self._find_numeric_candidate(normalized, hint="balance")
                description = " ".join(normalized[1:3]).strip()
                if not any([date_value, debit, credit, balance]):
                    continue
                transactions.append(
                    {
                        "date": date_value,
                        "description": description,
                        "debit": debit or 0.0,
                        "credit": credit or 0.0,
                        "balance": balance or 0.0,
                        "raw": normalized,
                    }
                )

        # Text-line fallback.
        if not transactions:
            text = parsed.get("text", "")
            for line in text.splitlines():
                line = line.strip()
                if len(line) < 8:
                    continue
                date_value = self._find_date_in_text(line)
                if not date_value:
                    continue
                numbers = re.findall(r"(\d[\d,]*\.?\d*)", line)
                debit = self._to_float(numbers[-3]) if len(numbers) >= 3 else 0.0
                credit = self._to_float(numbers[-2]) if len(numbers) >= 2 else 0.0
                balance = self._to_float(numbers[-1]) if len(numbers) >= 1 else 0.0
                description = line.replace(date_value, "").strip()
                transactions.append(
                    {
                        "date": date_value,
                        "description": description,
                        "debit": debit,
                        "credit": credit,
                        "balance": balance,
                        "raw": line,
                    }
                )
        return transactions

    def _extract_transactions_from_dataframe(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        transactions: List[Dict[str, Any]] = []
        if df.empty:
            return transactions

        column_map = self._map_columns(df.columns.tolist())
        for _, row in df.iterrows():
            date_value = self._normalize_date(str(row.get(column_map["date"], "")).strip())
            description = str(row.get(column_map["description"], "")).strip()
            debit = self._to_float(row.get(column_map["debit"], 0.0))
            credit = self._to_float(row.get(column_map["credit"], 0.0))
            balance = self._to_float(row.get(column_map["balance"], 0.0))

            if not date_value and not description:
                continue
            transactions.append(
                {
                    "date": date_value,
                    "description": description,
                    "debit": debit,
                    "credit": credit,
                    "balance": balance,
                }
            )
        return transactions

    def _map_columns(self, columns: List[str]) -> Dict[str, str]:
        normalized = {col.lower().strip(): col for col in columns}
        mapping = {
            "date": "",
            "description": "",
            "debit": "",
            "credit": "",
            "balance": "",
        }

        for key, aliases in {
            "date": ["date", "txn date", "value date"],
            "description": ["description", "narration", "remarks", "particulars"],
            "debit": ["debit", "withdrawal", "dr"],
            "credit": ["credit", "deposit", "cr"],
            "balance": ["balance", "closing balance", "running balance"],
        }.items():
            for alias in aliases:
                for col_lower, original in normalized.items():
                    if alias in col_lower:
                        mapping[key] = original
                        break
                if mapping[key]:
                    break
        return mapping

    def _summarize(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        total_receipts = sum(max(0.0, tx.get("credit", 0.0)) for tx in transactions)
        total_payments = sum(max(0.0, tx.get("debit", 0.0)) for tx in transactions)
        balances = [tx.get("balance", 0.0) for tx in transactions if tx.get("balance", 0.0) > 0]
        avg_balance = (sum(balances) / len(balances)) if balances else 0.0
        month_end = max(balances[-5:]) if len(balances) >= 5 else (balances[-1] if balances else 0.0)
        opening = balances[0] if balances else 0.0
        closing = balances[-1] if balances else 0.0

        cheque_returns = 0
        emi_bounce_count = 0
        salary_credits = 0
        nach_mandates = 0
        round_cash_withdrawals = 0.0
        total_cheques = 0

        for tx in transactions:
            desc = (tx.get("description") or "").lower()
            debit = tx.get("debit", 0.0) or 0.0
            if "chq" in desc or "cheque" in desc:
                total_cheques += 1
            if "return" in desc and ("chq" in desc or "cheque" in desc):
                cheque_returns += 1
            if "emi" in desc and ("return" in desc or "bounce" in desc):
                emi_bounce_count += 1
            if "salary" in desc and tx.get("credit", 0.0) > 0:
                salary_credits += 1
            if "nach" in desc:
                nach_mandates += 1
            if "cash" in desc and debit > 0 and abs(debit - int(debit)) < 0.01:
                round_cash_withdrawals += debit

        return {
            "total_receipts": total_receipts,
            "total_payments": total_payments,
            "average_balance": avg_balance,
            "month_end_balance": month_end,
            "opening_balance": opening,
            "closing_balance": closing,
            "total_cheques_issued": total_cheques,
            "cheque_returns": cheque_returns,
            "salary_credits_count": salary_credits,
            "emi_bounce_count": emi_bounce_count,
            "nach_mandate_count": nach_mandates,
            "round_cash_withdrawals": round_cash_withdrawals,
        }

    def _detect_bank_name(self, text: str) -> str:
        content = (text or "").lower()
        for bank, pattern in self.BANK_SIGNATURES.items():
            if re.search(pattern, content):
                return bank
        return "UNKNOWN"

    def _find_date_in_row(self, row: List[str]) -> str:
        for value in row[:3]:
            normalized = self._normalize_date(value)
            if normalized:
                return normalized
        return ""

    def _find_date_in_text(self, line: str) -> str:
        for pattern in self.DATE_PATTERNS:
            match = re.search(pattern, line)
            if match:
                normalized = self._normalize_date(match.group(0))
                if normalized:
                    return normalized
        return ""

    def _normalize_date(self, value: str) -> str:
        value = (value or "").strip()
        if not value:
            return ""
        fmts = [
            "%d-%m-%Y",
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%d-%b-%Y",
            "%d-%b-%y",
            "%d/%b/%Y",
        ]
        for fmt in fmts:
            try:
                return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
            except Exception:
                continue
        return value

    def _find_numeric_candidate(self, row: List[str], hint: str) -> Optional[float]:
        hint_aliases = {
            "debit": ["debit", "withdrawal", "dr"],
            "credit": ["credit", "deposit", "cr"],
            "balance": ["balance", "closing"],
        }
        # if the row includes hint terms, parse numbers from the same row.
        text = " ".join(row).lower()
        numbers = [self._to_float(match) for match in re.findall(r"\d[\d,]*\.?\d*", text)]
        numbers = [num for num in numbers if num is not None]
        if not numbers:
            return None
        if any(alias in text for alias in hint_aliases.get(hint, [])):
            if hint == "balance":
                return numbers[-1]
            if hint == "credit":
                return numbers[-2] if len(numbers) >= 2 else numbers[-1]
            if hint == "debit":
                return numbers[-3] if len(numbers) >= 3 else numbers[0]
        return numbers[-1]

    @staticmethod
    def _to_float(value: Any) -> Optional[float]:
        if value is None:
            return None
        try:
            return float(str(value).replace(",", "").strip())
        except Exception:
            return None
