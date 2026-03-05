import re
from typing import Any, Dict, List, Optional

from external_connectors import ECourtsLiveConnector, LiveConnectorError, MCALiveConnector
from models import ChargeRecord, CompanyProfile, LegalCaseRecord, LegalIntelligenceResult


class LegalDocumentScanner:
    """
    Sub-task 1E:
    - MCA CHG-1 charge registry pull
    - Existing covenant extraction from sanction docs
    - eCourts litigation integration
    """

    def __init__(self):
        self.mca_connector = MCALiveConnector()
        self.ecourts_connector = ECourtsLiveConnector()

    def scan(
        self,
        company_profile: CompanyProfile,
        sanction_texts: List[str],
        use_live_mca: bool = False,
        use_live_ecourts: bool = False,
    ) -> LegalIntelligenceResult:
        mca_charges: List[ChargeRecord] = []
        ecourts_cases: List[LegalCaseRecord] = []
        covenants: List[str] = self._extract_covenants(sanction_texts)
        risk_flags: List[str] = []

        if use_live_mca and company_profile.cin:
            mca_data = self._safe_fetch_mca(company_profile.cin, risk_flags)
            mca_charges = self._map_mca_charges(mca_data)

        if use_live_ecourts:
            party = company_profile.company_name
            ecourt_data = self._safe_fetch_ecourts(party, risk_flags)
            ecourts_cases = self._map_ecourts_cases(ecourt_data)

        if len(mca_charges) > 3:
            risk_flags.append(f"High charge registry count detected ({len(mca_charges)} active charges).")
        if any(case.case_type.lower().startswith("criminal") for case in ecourts_cases):
            risk_flags.append("Criminal litigation exposure detected in eCourts records.")

        return LegalIntelligenceResult(
            mca_charges=mca_charges,
            ecourts_cases=ecourts_cases,
            extracted_covenants=covenants,
            risk_flags=risk_flags,
        )

    def _safe_fetch_mca(self, cin: str, warnings: List[str]) -> Dict[str, Any]:
        try:
            return self.mca_connector.fetch_charges(cin)
        except LiveConnectorError as exc:
            warnings.append(str(exc))
            return {}

    def _safe_fetch_ecourts(self, party_name: str, warnings: List[str]) -> Dict[str, Any]:
        try:
            return self.ecourts_connector.search_cases(party_name)
        except LiveConnectorError as exc:
            warnings.append(str(exc))
            return {}

    def _extract_covenants(self, sanction_texts: List[str]) -> List[str]:
        patterns = [
            r"dscr\s*(?:shall|must|to be maintained)\s*(?:at|above|minimum)?\s*([0-9\.x]+)",
            r"current ratio\s*(?:shall|must|to be maintained)\s*(?:at|above|minimum)?\s*([0-9\.x]+)",
            r"debt[-\s]?equity\s*ratio\s*(?:shall|must|not exceed)\s*([0-9\.x]+)",
            r"quarterly financial statements",
            r"promoter share pledge",
            r"no additional borrowing without lender consent",
            r"escrow account",
        ]

        extracted: List[str] = []
        for text in sanction_texts:
            lowered = (text or "").lower()
            for pattern in patterns:
                for match in re.finditer(pattern, lowered):
                    if match.groups():
                        key_label = pattern.split("\\s*")[0].replace("(?:", "").replace("\\", "")
                        extracted.append(f"{key_label}: {match.group(1)}")
                    else:
                        extracted.append(match.group(0))

        # De-duplicate while preserving order.
        seen = set()
        unique = []
        for item in extracted:
            key = item.strip().lower()
            if key in seen:
                continue
            seen.add(key)
            unique.append(item.strip())
        return unique

    def _map_mca_charges(self, payload: Dict[str, Any]) -> List[ChargeRecord]:
        records = payload.get("charges") or payload.get("data") or []
        result: List[ChargeRecord] = []
        for item in records:
            result.append(
                ChargeRecord(
                    charge_id=str(item.get("charge_id") or item.get("id") or ""),
                    lender_name=str(item.get("lender_name") or item.get("charge_holder") or ""),
                    amount_secured=self._to_float(item.get("amount_secured") or item.get("amount")),
                    creation_date=item.get("creation_date") or item.get("date_of_creation"),
                    satisfaction_date=item.get("satisfaction_date") or item.get("date_of_satisfaction"),
                    status=str(item.get("status") or "UNKNOWN"),
                )
            )
        return result

    def _map_ecourts_cases(self, payload: Dict[str, Any]) -> List[LegalCaseRecord]:
        records = payload.get("cases") or payload.get("data") or []
        result: List[LegalCaseRecord] = []
        for item in records:
            result.append(
                LegalCaseRecord(
                    case_id=str(item.get("case_id") or item.get("cnr") or ""),
                    forum=str(item.get("forum") or item.get("court_name") or ""),
                    case_type=str(item.get("case_type") or ""),
                    status=str(item.get("status") or ""),
                    amount_at_stake=self._to_float(item.get("amount_at_stake") or item.get("claim_amount")),
                    filed_date=item.get("filed_date") or item.get("registration_date"),
                    summary=str(item.get("summary") or item.get("description") or ""),
                )
            )
        return result

    @staticmethod
    def _to_float(value: Optional[Any]) -> float:
        if value is None:
            return 0.0
        try:
            text = str(value).replace(",", "").strip()
            if not text:
                return 0.0
            return float(text)
        except Exception:
            return 0.0
