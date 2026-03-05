import re
from typing import Dict, List, Optional

from external_connectors import LiveConnectorError, OpenAIMultimodalConnector
from models import FinancialMetrics, SiteVisitInsight, SiteVisitObservation


class SiteVisitIntelligenceEngine:
    """
    Sub-task 1F:
    - Whisper transcription (audio input)
    - GPT-4o vision assessment (photo input)
    - Structured field extraction into site-visit insights
    """

    def __init__(self):
        self.multimodal_connector = OpenAIMultimodalConnector()

    def analyze(
        self,
        voice_note: Optional[str],
        site_visit: Optional[SiteVisitObservation],
        financial_data: List[FinancialMetrics],
    ) -> SiteVisitInsight:
        """
        Text-based fallback analysis used in existing appraisal flow.
        This does not invoke external providers.
        """
        transcription = (voice_note or "").strip()
        if not transcription and site_visit:
            transcription = site_visit.free_form_notes

        capacity = self._extract_capacity(transcription)
        workforce_signal = self._extract_workforce_signal(transcription)
        inventory_signal = self._extract_inventory_signal(transcription)
        equipment_signal = self._extract_equipment_signal(transcription)

        risk_flags = self._build_risk_flags(
            capacity=capacity,
            workforce_signal=workforce_signal,
            inventory_signal=inventory_signal,
            equipment_signal=equipment_signal,
            financial_data=financial_data,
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

    def analyze_multimodal(
        self,
        audio_file_path: str,
        image_file_path: Optional[str],
        financial_data: List[FinancialMetrics],
        site_visit: Optional[SiteVisitObservation] = None,
        additional_notes: str = "",
    ) -> SiteVisitInsight:
        """
        Live multimodal flow:
        Whisper -> transcription, GPT-4o vision -> image assessment, LLM -> structured fields.
        """
        if not self.multimodal_connector.is_configured():
            raise LiveConnectorError("OpenAI multimodal connector not configured (OPENAI_API_KEY missing).")

        transcription = self.multimodal_connector.transcribe_audio(audio_file_path)
        if additional_notes:
            transcription = f"{transcription}\n\nAdditional Notes: {additional_notes}".strip()

        image_assessment: Dict[str, object] = {}
        if image_file_path:
            image_assessment = self.multimodal_connector.assess_equipment_photo(image_file_path)

        extracted = self.multimodal_connector.extract_site_visit_fields(
            transcription=transcription,
            image_assessment=image_assessment,
        )

        capacity = self._to_float(extracted.get("capacity_utilization"))
        workforce_signal = str(extracted.get("workforce_signal") or "unknown")
        inventory_signal = str(extracted.get("inventory_signal") or "unknown")
        equipment_signal = str(extracted.get("equipment_signal") or "unknown")
        risk_flags = [str(item) for item in extracted.get("risk_flags", []) if str(item).strip()]

        risk_flags.extend(
            self._build_risk_flags(
                capacity=capacity,
                workforce_signal=workforce_signal,
                inventory_signal=inventory_signal,
                equipment_signal=equipment_signal,
                financial_data=financial_data,
            )
        )

        if site_visit and site_visit.capacity_utilization > 0 and capacity is None:
            capacity = site_visit.capacity_utilization

        # De-duplicate risk flags.
        deduped_flags: List[str] = []
        seen = set()
        for flag in risk_flags:
            key = flag.strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            deduped_flags.append(flag.strip())

        return SiteVisitInsight(
            transcription=transcription,
            extracted_capacity_utilization=capacity,
            workforce_signal=workforce_signal,
            inventory_signal=inventory_signal,
            equipment_signal=equipment_signal,
            image_assessment=image_assessment,
            risk_flags=deduped_flags,
        )

    def _build_risk_flags(
        self,
        capacity: Optional[float],
        workforce_signal: str,
        inventory_signal: str,
        equipment_signal: str,
        financial_data: List[FinancialMetrics],
    ) -> List[str]:
        risk_flags: List[str] = []

        if inventory_signal.lower() in {"risk", "stressed", "high"}:
            risk_flags.append("Slow-moving or aging inventory signal from site notes.")
        if workforce_signal.lower() in {"low", "stressed"}:
            risk_flags.append("Workforce stress indicator identified from site notes.")
        if equipment_signal.lower() in {"poor", "weak", "critical"}:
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
        return risk_flags

    def _extract_capacity(self, text: str) -> Optional[float]:
        if not text:
            return None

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

        pct_match = re.search(
            r"(?:capacity|utilization|running\s*at)\D{0,10}(\d{1,3}(?:\.\d+)?)\s*%",
            text,
            re.IGNORECASE,
        )
        if pct_match:
            return max(0.0, min(100.0, float(pct_match.group(1))))

        if re.search(r"\bhalf\b", text, re.IGNORECASE):
            return 50.0
        return None

    @staticmethod
    def _extract_workforce_signal(text: str) -> str:
        if not text:
            return "unknown"
        low_markers = ("tired", "low morale", "absent", "attrition", "struggle", "fatigue")
        high_markers = ("motivated", "energetic", "stable workforce", "well staffed")
        lowered = text.lower()
        if any(marker in lowered for marker in low_markers):
            return "low"
        if any(marker in lowered for marker in high_markers):
            return "high"
        return "neutral"

    @staticmethod
    def _extract_inventory_signal(text: str) -> str:
        if not text:
            return "unknown"
        risk_markers = ("old inventory", "pile", "slow moving", "obsolete", "stagnant")
        if any(marker in text.lower() for marker in risk_markers):
            return "risk"
        return "normal"

    @staticmethod
    def _extract_equipment_signal(text: str) -> str:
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

    @staticmethod
    def _to_float(value: Optional[object]) -> Optional[float]:
        if value is None:
            return None
        try:
            return float(str(value).replace("%", "").strip())
        except Exception:
            return None
