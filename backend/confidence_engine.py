from typing import List, Optional

from models import (
    CIBILSnapshot,
    ConfidenceLevel,
    CreditAppraisalRequest,
    ResearchFinding,
    SourceConfidence,
)


class ConfidenceEngine:
    """
    Assigns confidence scores to each evidence stream so recommendations can
    explicitly communicate data reliability.
    """

    def __init__(self):
        self.base_confidence = {
            "GST": 0.98,
            "BANK": 0.90,
            "FINANCIALS": 0.86,
            "RESEARCH": 0.70,
            "SITE_VISIT": 0.85,
            "CIBIL": 0.88,
        }

    def assess(
        self,
        request: CreditAppraisalRequest,
        research_findings: List[ResearchFinding],
        cibil_snapshot: Optional[CIBILSnapshot] = None,
    ) -> List[SourceConfidence]:
        scores: List[SourceConfidence] = []

        gst_avg = self._avg([item.confidence_score for item in request.gst_data or []], 1.0)
        scores.append(
            self._build_score(
                "GST Data",
                self._blend(self.base_confidence["GST"], gst_avg),
                "Primary source data with digital filing trail.",
            )
        )

        bank_avg = self._avg([item.confidence_score for item in request.bank_statements or []], 0.85)
        scores.append(
            self._build_score(
                "Bank Statements",
                self._blend(self.base_confidence["BANK"], bank_avg),
                "Machine-generated statements, subject to parser coverage quality.",
            )
        )

        fin_avg = self._avg(
            [item.confidence_score for item in request.financial_statements or []],
            0.80,
        )
        scores.append(
            self._build_score(
                "Financial Statements",
                self._blend(self.base_confidence["FINANCIALS"], fin_avg),
                "Audited disclosures; quality depends on extraction fidelity and restatement risk.",
            )
        )

        research_avg = self._avg([item.confidence_score for item in research_findings], 0.60)
        scores.append(
            self._build_score(
                "External Research",
                self._blend(self.base_confidence["RESEARCH"], research_avg),
                "Secondary-source intelligence from web/legal/regulatory research.",
            )
        )

        site_presence = bool(request.site_visit or request.site_visit_voice_note)
        site_raw = 0.90 if site_presence else 0.40
        scores.append(
            self._build_score(
                "Site Visit Insight",
                self._blend(self.base_confidence["SITE_VISIT"], site_raw),
                "Primary but subjective signal; strengthened by on-ground observations.",
            )
        )

        if cibil_snapshot:
            scores.append(
                self._build_score(
                    "CIBIL Commercial",
                    self._blend(self.base_confidence["CIBIL"], cibil_snapshot.confidence_score),
                    "Commercial bureau signal based on parsed CMR fields.",
                )
            )

        return scores

    def aggregate(self, source_scores: List[SourceConfidence]) -> float:
        if not source_scores:
            return 0.0
        return sum(item.confidence for item in source_scores) / len(source_scores)

    def _build_score(self, source_name: str, confidence: float, rationale: str) -> SourceConfidence:
        clipped = max(0.0, min(1.0, confidence))
        return SourceConfidence(
            source_name=source_name,
            confidence=round(clipped, 4),
            confidence_level=self._level(clipped),
            rationale=rationale,
        )

    @staticmethod
    def _avg(values: List[float], fallback: float) -> float:
        cleaned = [v for v in values if v >= 0]
        if not cleaned:
            return fallback
        return sum(cleaned) / len(cleaned)

    @staticmethod
    def _blend(base: float, observed: float) -> float:
        return (base * 0.6) + (observed * 0.4)

    @staticmethod
    def _level(score: float) -> ConfidenceLevel:
        if score >= 0.85:
            return ConfidenceLevel.HIGH
        if score >= 0.65:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.LOW
