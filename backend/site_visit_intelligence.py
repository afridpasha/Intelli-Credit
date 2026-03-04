import re
from typing import List, Optional

from models import FinancialMetrics, SiteVisitInsight, SiteVisitObservation


class SiteVisitIntelligenceEngine:
    """
    Voice/text-to-insight extraction for site visits.
    This prototype uses deterministic parsing so it works without external APIs.
    """

    def transcribe_voice_note(self, voice_note: Optional[str]) -> str:
        # Placeholder transcription hook; external Whisper integration can replace this.
        return (voice_note or "").strip()

    def analyze(
        self,
        voice_note: Optional[str],
        site_visit: Optional[SiteVisitObservation],
        financial_data: List[FinancialMetrics],
    ) -> SiteVisitInsight:
        transcription = self.transcribe_voice_note(voice_note)
        if not transcription and site_visit:
            transcription = site_visit.free_form_notes

        capacity = self._extract_capacity(transcription)
        workforce_signal = self._extract_workforce_signal(transcription)
        inventory_signal = self._extract_inventory_signal(transcription)
        equipment_signal = self._extract_equipment_signal(transcription)

        risk_flags: List[str] = []
        if inventory_signal == "risk":
            risk_flags.append("Slow-moving or aging inventory signal from site notes.")
        if workforce_signal == "low":
            risk_flags.append("Workforce stress indicator identified from site notes.")
        if equipment_signal == "poor":
            risk_flags.append("Equipment condition appears weak from site notes.")

        reported_capacity = (
            financial_data[-1].reported_capacity_utilization if financial_data else 0.0
        )
        if capacity is not None and reported_capacity > 0:
            gap = abs(reported_capacity - capacity)
            if gap >= 25:
                risk_flags.append(
                    f"Capacity conflict: financial model shows {reported_capacity:.0f}%, "
                    f"site insight indicates {capacity:.0f}%."
                )

        if site_visit and site_visit.capacity_utilization > 0 and capacity is None:
            capacity = site_visit.capacity_utilization

        return SiteVisitInsight(
            transcription=transcription,
            extracted_capacity_utilization=capacity,
            workforce_signal=workforce_signal,
            inventory_signal=inventory_signal,
            equipment_signal=equipment_signal,
            risk_flags=risk_flags,
        )

    def _extract_capacity(self, text: str) -> Optional[float]:
        if not text:
            return None

        # Pattern 1: "3 out of 8 machines"
        ratio_match = re.search(
            r"(\d+(?:\.\d+)?)\s*out\s*of\s*(\d+(?:\.\d+)?)\s*machines?",
            text,
            re.IGNORECASE,
        )
        if ratio_match:
            running = float(ratio_match.group(1))
            total = float(ratio_match.group(2))
            if total > 0:
                return max(0.0, min(100.0, (running / total) * 100.0))

        # Pattern 2: "capacity utilization 40%"
        pct_match = re.search(
            r"(?:capacity|utilization|running\s*at)\D{0,10}(\d{1,3}(?:\.\d+)?)\s*%",
            text,
            re.IGNORECASE,
        )
        if pct_match:
            return max(0.0, min(100.0, float(pct_match.group(1))))

        # Pattern 3: "plant is half running"
        if re.search(r"\bhalf\b", text, re.IGNORECASE):
            return 50.0

        return None

    def _extract_workforce_signal(self, text: str) -> str:
        if not text:
            return "unknown"
        low_markers = ("tired", "low morale", "absent", "attrition", "struggle")
        high_markers = ("motivated", "energetic", "stable workforce", "well staffed")
        lowered = text.lower()
        if any(marker in lowered for marker in low_markers):
            return "low"
        if any(marker in lowered for marker in high_markers):
            return "high"
        return "neutral"

    def _extract_inventory_signal(self, text: str) -> str:
        if not text:
            return "unknown"
        risk_markers = ("old inventory", "pile", "slow moving", "obsolete", "stagnant")
        if any(marker in text.lower() for marker in risk_markers):
            return "risk"
        return "normal"

    def _extract_equipment_signal(self, text: str) -> str:
        if not text:
            return "unknown"
        poor_markers = ("rust", "broken", "obsolete machinery", "poor condition", "downtime")
        good_markers = ("well maintained", "new machinery", "good condition")
        lowered = text.lower()
        if any(marker in lowered for marker in poor_markers):
            return "poor"
        if any(marker in lowered for marker in good_markers):
            return "good"
        return "neutral"
