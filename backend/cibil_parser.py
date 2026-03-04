import re
from typing import Optional

from models import CIBILSnapshot


class CIBILParser:
    """
    Parser for key commercial CIBIL/CMR fields from OCR text.
    Keeps deterministic regex-based extraction for hackathon reliability.
    """

    def parse(self, text: str) -> CIBILSnapshot:
        if not text:
            return CIBILSnapshot(confidence_score=0.0)

        score = self._extract_int(
            text,
            [
                r"CMR\s*Score\s*[:\-]?\s*(\d{1,4})",
                r"CIBIL\s*Rank\s*[:\-]?\s*(\d{1,4})",
            ],
        )
        overdue = self._extract_amount(
            text,
            [
                r"Overdue\s*Amount\s*[:\-]?\s*([^\n\r]+)",
                r"Outstanding\s*Overdue\s*[:\-]?\s*([^\n\r]+)",
            ],
        )
        suits = self._extract_int(
            text,
            [
                r"Suit\s*Filed\s*Cases?\s*[:\-]?\s*(\d+)",
                r"Legal\s*Cases?\s*[:\-]?\s*(\d+)",
            ],
        )
        write_off = self._extract_amount(
            text,
            [
                r"Write[\s\-]*off\s*Amount\s*[:\-]?\s*([^\n\r]+)",
                r"Total\s*Write[\s\-]*off\s*[:\-]?\s*([^\n\r]+)",
            ],
        )
        dpd = self._extract_int(
            text,
            [
                r"Max(?:imum)?\s*DPD\s*[:\-]?\s*(\d+)",
                r"Days\s*Past\s*Due\s*[:\-]?\s*(\d+)",
            ],
        )

        found_fields = sum(
            [
                score is not None,
                overdue is not None,
                suits is not None,
                write_off is not None,
                dpd is not None,
            ]
        )
        confidence = min(0.98, found_fields / 5.0)

        return CIBILSnapshot(
            cmr_score=score,
            overdue_amount=overdue or 0.0,
            suit_filed_count=suits or 0,
            write_off_amount=write_off or 0.0,
            max_days_past_due=dpd or 0,
            confidence_score=confidence,
        )

    def _extract_int(self, text: str, patterns: list[str]) -> Optional[int]:
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    continue
        return None

    def _extract_amount(self, text: str, patterns: list[str]) -> Optional[float]:
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if not match:
                continue
            raw = match.group(1)
            amount = self._parse_amount(raw)
            if amount is not None:
                return amount
        return None

    @staticmethod
    def _parse_amount(raw: str) -> Optional[float]:
        cleaned = raw.replace(",", "").strip().lower()
        scale = 1.0
        if "cr" in cleaned or "crore" in cleaned:
            scale = 10_000_000.0
        elif "lakh" in cleaned:
            scale = 100_000.0

        number_match = re.search(r"(\d+(?:\.\d+)?)", cleaned)
        if not number_match:
            return None

        try:
            return float(number_match.group(1)) * scale
        except ValueError:
            return None
