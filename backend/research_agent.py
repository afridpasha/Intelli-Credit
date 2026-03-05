import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple
from urllib.parse import parse_qs, unquote, urlparse

import requests
from bs4 import BeautifulSoup

from config import settings
from models import (
    Agent2ResearchState,
    CompanySentimentTimeline,
    EmployeeCountSignal,
    LitigationExposure,
    MonthlySentimentPoint,
    PromoterRiskProfile,
    RegulatoryFlag,
    ResearchFinding,
    RiskLevel,
    SectorOutlook,
)


class ResearchAgent:
    """
    Agent 2 multi-agent research orchestrator:
    2A promoter intelligence, 2B company intelligence,
    2C sector intelligence, 2D legal intelligence, 2E regulatory compliance.
    """

    OFFICIAL_DOMAIN_GROUPS = {
        "rbi": ["rbi.org.in"],
        "sebi": ["sebi.gov.in"],
        "mca": ["mca.gov.in", "mca21.gov.in"],
        "ecourts": ["ecourts.gov.in", "indiankanoon.org"],
        "nclt": ["nclt.gov.in", "nclat.nic.in", "ibbi.gov.in"],
        "drt": ["drt.gov.in", "drat.gov.in", "indiankanoon.org"],
        "gst": ["cbic.gov.in", "gst.gov.in"],
        "policy": ["pib.gov.in", "dpiit.gov.in", "commerce.gov.in", "finmin.gov.in"],
        "employment": ["linkedin.com", "ambitionbox.com"],
        "aml": ["enforcementdirectorate.gov.in", "fiuindia.gov.in", "rbi.org.in"],
        "companies_act": ["mca.gov.in", "mca21.gov.in"],
        "nic": ["mca.gov.in", "dpiit.gov.in", "msme.gov.in"],
    }

    SECTOR_TO_NIC = {
        "manufacturing": "C",
        "textiles": "1311-1399",
        "pharma": "2100",
        "infrastructure": "4100-4390",
        "fmcg": "1000-1100",
        "services": "J/K/L/M/N",
        "real estate": "6810-6820",
        "nbfc": "6492",
    }

    ENTITY_STOPWORDS = {
        "private",
        "limited",
        "ltd",
        "pvt",
        "llp",
        "inc",
        "india",
        "company",
        "co",
        "the",
        "and",
        "of",
    }

    def __init__(self):
        self.tavily_api_key = settings.tavily_api_key
        self.use_tavily = bool(self.tavily_api_key and "your_" not in self.tavily_api_key.lower())
        self.timeout = max(10, int(settings.live_provider_timeout_sec))
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                )
            }
        )
        self._search_cache: Dict[Tuple[str, int, str, bool], List[Dict[str, Any]]] = {}

    def run_agent2(
        self,
        company_name: str,
        promoter_name: Optional[str] = None,
        sector: Optional[str] = None,
        nic_code: Optional[str] = None,
        listed_entity: bool = False,
        include_regulatory: bool = True,
    ) -> Agent2ResearchState:
        warnings: List[str] = []
        company_name = (company_name or "").strip()
        promoter_name = (promoter_name or "").strip() or None
        sector = (sector or "").strip() or None

        promoter_findings: List[ResearchFinding] = []
        promoter_profile: Optional[PromoterRiskProfile] = None
        if promoter_name and promoter_name.lower() != "unknown":
            promoter_findings, promoter_profile = self._run_promoter_intelligence(promoter_name)

        company_findings, company_timeline = self._run_company_intelligence(company_name)

        sector_findings: List[ResearchFinding] = []
        sector_outlook: Optional[SectorOutlook] = None
        if sector:
            sector_findings, sector_outlook = self._run_sector_intelligence(
                sector=sector,
                nic_code=nic_code,
            )

        legal_findings, litigation_exposure = self._run_legal_intelligence(
            company_name=company_name,
            promoter_name=promoter_name,
        )

        regulatory_findings: List[ResearchFinding] = []
        regulatory_flags: List[RegulatoryFlag] = []
        if include_regulatory:
            regulatory_findings, regulatory_flags = self._run_regulatory_compliance(
                sector=sector or "",
                company_name=company_name,
                listed_entity=listed_entity,
                promoter_profile=promoter_profile,
                litigation_exposure=litigation_exposure,
                evidence=promoter_findings + company_findings + sector_findings + legal_findings,
            )

        all_findings = self._deduplicate(
            promoter_findings
            + company_findings
            + sector_findings
            + legal_findings
            + regulatory_findings
        )

        if promoter_profile:
            promoter_profile.key_findings = self._top_negative_findings(promoter_findings, limit=6)

        company_timeline.key_company_events = self._top_recent_findings(company_findings, limit=8)
        litigation_exposure.high_severity_cases = self._top_negative_findings(legal_findings, limit=6)

        if not all_findings:
            warnings.append(
                "No verifiable public web evidence retrieved. Check internet connectivity and API configuration."
            )

        return Agent2ResearchState(
            promoter_risk_profile=promoter_profile,
            company_sentiment_timeline=company_timeline,
            sector_outlook=sector_outlook,
            litigation_exposure=litigation_exposure,
            regulatory_flags=regulatory_flags,
            findings=all_findings,
            warnings=warnings,
        )

    def research_company(
        self,
        company_name: str,
        promoter_name: Optional[str] = None,
        sector: Optional[str] = None,
        nic_code: Optional[str] = None,
        listed_entity: bool = False,
        include_regulatory: bool = True,
    ) -> List[ResearchFinding]:
        state = self.run_agent2(
            company_name=company_name,
            promoter_name=promoter_name,
            sector=sector,
            nic_code=nic_code,
            listed_entity=listed_entity,
            include_regulatory=include_regulatory,
        )
        return state.findings

    def _run_promoter_intelligence(
        self,
        promoter_name: str,
    ) -> Tuple[List[ResearchFinding], PromoterRiskProfile]:
        search_plan = [
            ("npa", f"\"{promoter_name}\" NPA India bank default"),
            ("sebi_enforcement", f"\"{promoter_name}\" SEBI order enforcement", self.OFFICIAL_DOMAIN_GROUPS["sebi"]),
            ("court_case", f"\"{promoter_name}\" court case India"),
            (
                "rbi_wilful_defaulter",
                f"\"{promoter_name}\" wilful defaulter RBI",
                self.OFFICIAL_DOMAIN_GROUPS["rbi"],
            ),
            ("mca_directorship", f"\"{promoter_name}\" director MCA", self.OFFICIAL_DOMAIN_GROUPS["mca"]),
        ]

        findings: List[ResearchFinding] = []
        observed_directorship_count = 0

        for item in search_plan:
            if len(item) == 2:
                signal_type, query = item
                domains = None
            else:
                signal_type, query, domains = item

            results = self._search_web(query=query, max_results=5, domains=domains)
            for result in results:
                text = f"{result.get('title', '')} {result.get('content', '')}"
                relevance = self._entity_relevance_score(text=text, entity_name=promoter_name)
                if relevance < 0.34:
                    continue

                sentiment = self._analyze_sentiment(text)
                adverse_signal = self._is_adverse_promoter_signal(text=text, signal_type=signal_type)
                if adverse_signal and sentiment == "neutral":
                    sentiment = "negative"

                if signal_type == "mca_directorship":
                    extracted_count = self._extract_directorship_count(text)
                    if extracted_count:
                        observed_directorship_count = max(observed_directorship_count, extracted_count)

                finding = self._build_finding(
                    category="promoter",
                    result=result,
                    sentiment=sentiment,
                    metadata={
                        "sub_agent": "2A",
                        "signal_type": signal_type,
                        "entity_relevance": round(relevance, 4),
                        "adverse_signal": adverse_signal,
                    },
                )
                findings.append(finding)

        findings = self._deduplicate(findings)

        npa_mentions = self._count_signal_mentions(findings, signal_type="npa", adverse_only=True)
        sebi_mentions = self._count_signal_mentions(findings, signal_type="sebi_enforcement", adverse_only=True)
        court_mentions = self._count_signal_mentions(findings, signal_type="court_case", adverse_only=True)
        wilful_mentions = self._count_signal_mentions(
            findings,
            signal_type="rbi_wilful_defaulter",
            adverse_only=True,
        )
        mca_mentions = max(
            observed_directorship_count,
            self._count_signal_mentions(findings, signal_type="mca_directorship", adverse_only=False),
        )
        adverse_count = npa_mentions + sebi_mentions + court_mentions + wilful_mentions

        risk_score = min(
            100.0,
            (npa_mentions * 19.0)
            + (sebi_mentions * 18.0)
            + (court_mentions * 11.0)
            + (wilful_mentions * 26.0)
            + (max(0, mca_mentions - 3) * 1.8),
        )

        profile = PromoterRiskProfile(
            promoter_name=promoter_name,
            risk_score=round(risk_score, 2),
            risk_level=self._risk_level_from_score(risk_score),
            adverse_event_count=adverse_count,
            npa_mentions=npa_mentions,
            sebi_enforcement_mentions=sebi_mentions,
            court_case_mentions=court_mentions,
            rbi_wilful_defaulter_mentions=wilful_mentions,
            mca_directorship_mentions=mca_mentions,
        )
        return findings, profile

    def _run_company_intelligence(
        self,
        company_name: str,
    ) -> Tuple[List[ResearchFinding], CompanySentimentTimeline]:
        findings: List[ResearchFinding] = []
        employee_signals: List[EmployeeCountSignal] = []
        supply_chain_signals: List[ResearchFinding] = []
        customer_concentration_signals: List[ResearchFinding] = []

        news_results = self._search_news_google(company_name, lookback_months=24, max_results=35)
        for result in news_results:
            text = f"{result.get('title', '')} {result.get('content', '')}"
            relevance = self._entity_relevance_score(text=text, entity_name=company_name)
            if relevance < 0.34:
                continue

            sentiment = self._analyze_sentiment(text)
            finding = self._build_finding(
                category="company",
                result=result,
                sentiment=sentiment,
                metadata={
                    "sub_agent": "2B",
                    "signal_type": "news_sentiment",
                    "entity_relevance": round(relevance, 4),
                },
            )
            findings.append(finding)

        search_plan = [
            ("general_news", f"\"{company_name}\" India latest business news"),
            ("supply_chain", f"\"{company_name}\" supply chain disruption vendor delay"),
            ("customer_concentration", f"\"{company_name}\" customer concentration dependency"),
            (
                "employee_linkedin",
                f"site:linkedin.com/company \"{company_name}\" employees",
                self.OFFICIAL_DOMAIN_GROUPS["employment"],
            ),
            (
                "employee_ambitionbox",
                f"site:ambitionbox.com \"{company_name}\" employees",
                self.OFFICIAL_DOMAIN_GROUPS["employment"],
            ),
        ]

        for item in search_plan:
            if len(item) == 2:
                signal_type, query = item
                domains = None
            else:
                signal_type, query, domains = item

            results = self._search_web(
                query=query,
                max_results=6,
                domains=domains,
                prefer_news=signal_type in {"general_news", "supply_chain", "customer_concentration"},
            )
            for result in results:
                text = f"{result.get('title', '')} {result.get('content', '')}"
                relevance = self._entity_relevance_score(text=text, entity_name=company_name)
                if (signal_type.startswith("employee_") and relevance < 0.2) or (
                    not signal_type.startswith("employee_") and relevance < 0.34
                ):
                    continue

                sentiment = self._analyze_sentiment(text)
                finding = self._build_finding(
                    category="company",
                    result=result,
                    sentiment=sentiment,
                    metadata={
                        "sub_agent": "2B",
                        "signal_type": signal_type,
                        "entity_relevance": round(relevance, 4),
                    },
                )
                findings.append(finding)

                if signal_type.startswith("employee_"):
                    count = self._extract_employee_count(text)
                    employee_signals.append(
                        EmployeeCountSignal(
                            source=finding.source,
                            url=finding.url,
                            observed_date=finding.date,
                            employee_count=count,
                            note=finding.title,
                        )
                    )

                lowered = text.lower()
                if signal_type == "supply_chain" or any(
                    kw in lowered
                    for kw in ("supply chain", "raw material", "logistics", "shipment delay", "vendor disruption")
                ):
                    supply_chain_signals.append(finding)

                if signal_type == "customer_concentration" or any(
                    kw in lowered for kw in ("customer concentration", "single customer", "major client", "order book")
                ):
                    customer_concentration_signals.append(finding)

        findings = self._deduplicate(findings)
        monthly_sentiment = self._build_monthly_sentiment(findings, lookback_months=24)
        employee_trend, employee_change_pct = self._estimate_employee_count_trend(employee_signals)

        positive = len([f for f in findings if f.sentiment == "positive"])
        negative = len([f for f in findings if f.sentiment == "negative"])
        if negative > positive:
            overall = "negative"
        elif positive > negative:
            overall = "positive"
        else:
            overall = "neutral"

        timeline = CompanySentimentTimeline(
            company_name=company_name,
            lookback_months=24,
            overall_sentiment=overall,
            monthly_sentiment=monthly_sentiment,
            employee_count_signals=employee_signals[:15],
            employee_count_trend=employee_trend,
            employee_count_change_pct=employee_change_pct,
            supply_chain_signals=self._top_recent_findings(supply_chain_signals, limit=8),
            customer_concentration_signals=self._top_recent_findings(
                customer_concentration_signals,
                limit=8,
            ),
        )
        return findings, timeline

    def _run_sector_intelligence(
        self,
        sector: str,
        nic_code: Optional[str],
    ) -> Tuple[List[ResearchFinding], SectorOutlook]:
        nic_mapping_findings = self._query_and_build(
            category="sector",
            signal_type="nic_mapping",
            query=f"India NIC code mapping {sector} sector",
            domains=self.OFFICIAL_DOMAIN_GROUPS["nic"],
            sub_agent="2C",
            max_results=4,
        )
        mapped_nic = (
            nic_code
            or self._extract_nic_from_findings(nic_mapping_findings)
            or self._resolve_nic_code(sector)
        )
        findings: List[ResearchFinding] = []
        findings.extend(nic_mapping_findings)

        rbi_master_direction_findings = self._query_and_build(
            category="sector",
            signal_type="rbi_master_direction",
            query=f"RBI master direction India {sector} sector {mapped_nic or ''}",
            domains=self.OFFICIAL_DOMAIN_GROUPS["rbi"],
            sub_agent="2C",
            max_results=5,
        )
        findings.extend(rbi_master_direction_findings)

        sebi_regulatory_change_findings = self._query_and_build(
            category="sector",
            signal_type="sebi_regulatory_change",
            query=f"SEBI circular amendment India {sector} sector",
            domains=self.OFFICIAL_DOMAIN_GROUPS["sebi"],
            sub_agent="2C",
            max_results=5,
        )
        findings.extend(sebi_regulatory_change_findings)

        ministry_policy_findings = self._query_and_build(
            category="sector",
            signal_type="ministry_policy",
            query=f"{sector} India PLI import duty ministry announcement",
            domains=self.OFFICIAL_DOMAIN_GROUPS["policy"],
            sub_agent="2C",
            max_results=6,
            prefer_news=True,
        )
        findings.extend(ministry_policy_findings)

        rbi_fsr_npa_findings = self._query_and_build(
            category="sector",
            signal_type="rbi_fsr_npa",
            query=f"RBI Financial Stability Report {sector} NPA trend {mapped_nic or ''}",
            domains=self.OFFICIAL_DOMAIN_GROUPS["rbi"],
            sub_agent="2C",
            max_results=5,
        )
        findings.extend(rbi_fsr_npa_findings)

        findings = self._deduplicate(findings)
        positive = len([f for f in findings if f.sentiment == "positive"])
        negative = len([f for f in findings if f.sentiment == "negative"])
        outlook = "neutral"
        if negative > positive:
            outlook = "negative"
        elif positive > negative:
            outlook = "positive"

        sector_outlook = SectorOutlook(
            sector=sector,
            nic_code=mapped_nic,
            outlook=outlook,
            rbi_master_direction_findings=self._deduplicate(rbi_master_direction_findings)[:8],
            sebi_regulatory_change_findings=self._deduplicate(sebi_regulatory_change_findings)[:8],
            ministry_policy_findings=self._deduplicate(ministry_policy_findings)[:8],
            rbi_fsr_npa_findings=self._deduplicate(rbi_fsr_npa_findings)[:8],
            key_headwinds=self._key_signal_titles(findings, sentiment="negative", limit=5),
            key_tailwinds=self._key_signal_titles(findings, sentiment="positive", limit=5),
        )
        return findings, sector_outlook

    def _run_legal_intelligence(
        self,
        company_name: str,
        promoter_name: Optional[str],
    ) -> Tuple[List[ResearchFinding], LitigationExposure]:
        findings: List[ResearchFinding] = []
        search_plan = [
            ("ecourts", f"\"{company_name}\" eCourts case status India", self.OFFICIAL_DOMAIN_GROUPS["ecourts"]),
            ("nclt_nclat", f"\"{company_name}\" NCLT NCLAT CIRP IBC", self.OFFICIAL_DOMAIN_GROUPS["nclt"]),
            ("drt", f"\"{company_name}\" DRT debt recovery tribunal", self.OFFICIAL_DOMAIN_GROUPS["drt"]),
            ("gst_dispute", f"\"{company_name}\" GST demand notice adjudication"),
        ]
        if promoter_name:
            search_plan.append(("promoter_case", f"\"{promoter_name}\" civil criminal case India"))

        civil_cases = 0
        criminal_cases = 0
        nclt_nclat_cases = 0
        drt_cases = 0
        gst_dispute_cases = 0
        total_amount = 0.0

        for item in search_plan:
            if len(item) == 2:
                signal_type, query = item
                domains = None
            else:
                signal_type, query, domains = item

            results = self._search_web(query=query, max_results=6, domains=domains)
            for result in results:
                text = f"{result.get('title', '')} {result.get('content', '')}"
                entity_name = promoter_name if signal_type == "promoter_case" and promoter_name else company_name
                relevance = self._entity_relevance_score(text=text, entity_name=entity_name)
                if relevance < 0.34:
                    continue

                sentiment = self._analyze_sentiment(text)
                if sentiment == "neutral":
                    sentiment = "negative"

                case_type = self._infer_case_type(text, signal_type)
                amount = self._extract_amount_inr(text)
                total_amount += amount

                finding = self._build_finding(
                    category="legal",
                    result=result,
                    sentiment=sentiment,
                    metadata={
                        "sub_agent": "2D",
                        "signal_type": signal_type,
                        "case_type": case_type,
                        "forum": signal_type,
                        "entity_relevance": round(relevance, 4),
                        "amount_at_stake_inr": round(amount, 2),
                    },
                )
                findings.append(finding)

                if case_type == "criminal":
                    criminal_cases += 1
                elif case_type == "civil":
                    civil_cases += 1
                if signal_type == "nclt_nclat":
                    nclt_nclat_cases += 1
                if signal_type == "drt":
                    drt_cases += 1
                if signal_type == "gst_dispute":
                    gst_dispute_cases += 1

        findings = self._deduplicate(findings)
        total_cases = len(findings)
        risk_index = (
            total_cases * 6
            + criminal_cases * 10
            + nclt_nclat_cases * 12
            + drt_cases * 8
            + gst_dispute_cases * 6
            + (10 if total_amount >= 500000000 else 0)
        )
        if risk_index >= 90:
            risk_level = RiskLevel.CRITICAL
        elif risk_index >= 55:
            risk_level = RiskLevel.HIGH
        elif risk_index >= 25:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW

        exposure = LitigationExposure(
            company_name=company_name,
            promoter_name=promoter_name,
            total_cases=total_cases,
            civil_cases=civil_cases,
            criminal_cases=criminal_cases,
            nclt_nclat_cases=nclt_nclat_cases,
            drt_cases=drt_cases,
            gst_dispute_cases=gst_dispute_cases,
            amount_at_stake_inr=round(total_amount, 2),
            risk_level=risk_level,
        )
        return findings, exposure

    def _run_regulatory_compliance(
        self,
        sector: str,
        company_name: str,
        listed_entity: bool,
        promoter_profile: Optional[PromoterRiskProfile],
        litigation_exposure: LitigationExposure,
        evidence: List[ResearchFinding],
    ) -> Tuple[List[ResearchFinding], List[RegulatoryFlag]]:
        findings: List[ResearchFinding] = []

        search_plan = [
            (
                "rbi_sector_restriction",
                f"RBI sector lending restriction India {sector}",
                self.OFFICIAL_DOMAIN_GROUPS["rbi"],
            ),
            (
                "sebi_disclosure",
                f"SEBI disclosure requirements India {company_name}",
                self.OFFICIAL_DOMAIN_GROUPS["sebi"],
            ),
            (
                "ibc_cirp_status",
                f"\"{company_name}\" CIRP IBC status NCLT",
                self.OFFICIAL_DOMAIN_GROUPS["nclt"],
            ),
            (
                "pmla_aml",
                f"\"{company_name}\" PMLA AML Enforcement Directorate",
                self.OFFICIAL_DOMAIN_GROUPS["aml"],
            ),
            (
                "companies_act_185_186",
                f"\"{company_name}\" Companies Act Section 185 186 related party loan",
                self.OFFICIAL_DOMAIN_GROUPS["companies_act"],
            ),
        ]

        for item in search_plan:
            if len(item) == 2:
                signal_type, query = item
                domains = None
            else:
                signal_type, query, domains = item
            findings.extend(
                self._query_and_build(
                    category="regulatory",
                    signal_type=signal_type,
                    query=query,
                    domains=domains,
                    sub_agent="2E",
                    max_results=5,
                )
            )

        findings = self._deduplicate(findings)
        combined = self._deduplicate(evidence + findings)

        def collect_sources(signal_type: str, extra_hits: Optional[List[ResearchFinding]] = None) -> List[str]:
            urls = self._supporting_sources(findings, signal_type)
            seen = {item.lower().strip() for item in urls}
            for finding in extra_hits or []:
                if not finding.url:
                    continue
                key = finding.url.lower().strip()
                if key in seen:
                    continue
                seen.add(key)
                urls.append(finding.url)
                if len(urls) >= 7:
                    break
            return urls

        rbi_hits = self._keyword_hits(
            combined,
            ["rbi", "master direction", "restriction", "prohibited", "risk weight", "exposure limit"],
        )
        rbi_flagged_hits = self._keyword_hits(
            rbi_hits,
            ["prohibited", "not permitted", "ban", "restriction", "blacklist", "negative list"],
        )
        if rbi_flagged_hits:
            rbi_flag = RegulatoryFlag(
                area="RBI Sector Restrictions",
                status="FLAGGED",
                risk_level=RiskLevel.HIGH,
                finding=f"RBI-linked restriction language found for sector context '{sector}'.",
                action_required="Escalate to credit policy committee before sanction.",
                supporting_sources=collect_sources("rbi_sector_restriction", rbi_flagged_hits),
            )
        elif rbi_hits:
            rbi_flag = RegulatoryFlag(
                area="RBI Sector Restrictions",
                status="REVIEW",
                risk_level=RiskLevel.MEDIUM,
                finding=f"RBI prudential guidance identified for sector context '{sector}'.",
                action_required="Validate policy applicability and apply tighter covenants if needed.",
                supporting_sources=collect_sources("rbi_sector_restriction", rbi_hits),
            )
        else:
            rbi_flag = RegulatoryFlag(
                area="RBI Sector Restrictions",
                status="CLEAR",
                risk_level=RiskLevel.LOW,
                finding="No RBI sector restriction trigger identified from retrieved evidence.",
                action_required="No additional action required.",
                supporting_sources=collect_sources("rbi_sector_restriction"),
            )

        sebi_hits = self._keyword_hits(
            combined,
            ["sebi", "disclosure", "material event", "regulation 30", "lodr", "insider trading"],
        )
        sebi_violation_hits = self._keyword_hits(
            sebi_hits,
            ["penalty", "adjudication", "violation", "show cause", "non-compliance"],
        )
        if listed_entity and sebi_violation_hits:
            sebi_flag = RegulatoryFlag(
                area="SEBI Disclosure Requirements",
                status="FLAGGED",
                risk_level=RiskLevel.HIGH,
                finding="SEBI compliance breach signals found for a listed-entity context.",
                action_required="Obtain legal sign-off and verify all pending SEBI filings/orders.",
                supporting_sources=collect_sources("sebi_disclosure", sebi_violation_hits),
            )
        elif listed_entity or sebi_hits:
            sebi_flag = RegulatoryFlag(
                area="SEBI Disclosure Requirements",
                status="REVIEW",
                risk_level=RiskLevel.MEDIUM,
                finding="SEBI disclosure applicability detected from listing context or public signals.",
                action_required="Confirm disclosure timelines and related-party governance controls.",
                supporting_sources=collect_sources("sebi_disclosure", sebi_hits),
            )
        else:
            sebi_flag = RegulatoryFlag(
                area="SEBI Disclosure Requirements",
                status="CLEAR",
                risk_level=RiskLevel.LOW,
                finding="No immediate SEBI disclosure trigger identified.",
                action_required="No additional action required.",
                supporting_sources=collect_sources("sebi_disclosure"),
            )

        ibc_hits = self._keyword_hits(combined, ["cirp", "ibc", "moratorium", "insolvency", "nclt", "nclat"])
        if litigation_exposure.nclt_nclat_cases > 0 or ibc_hits:
            ibc_flag = RegulatoryFlag(
                area="IBC/CIRP Status",
                status="FLAGGED",
                risk_level=RiskLevel.HIGH,
                finding="IBC/CIRP-linked signals detected in legal and regulatory evidence.",
                action_required="Complete insolvency diligence and legal forum verification before sanction.",
                supporting_sources=collect_sources("ibc_cirp_status", ibc_hits),
            )
        else:
            ibc_flag = RegulatoryFlag(
                area="IBC/CIRP Status",
                status="CLEAR",
                risk_level=RiskLevel.LOW,
                finding="No active IBC/CIRP trigger identified from retrieved evidence.",
                action_required="No additional action required.",
                supporting_sources=collect_sources("ibc_cirp_status"),
            )

        aml_hits = self._keyword_hits(
            combined,
            [
                "pmla",
                "aml",
                "money laundering",
                "enforcement directorate",
                "hawala",
                "fema violation",
                "predicate offence",
            ],
        )
        if aml_hits:
            pmla_flag = RegulatoryFlag(
                area="PMLA/AML Screening",
                status="FLAGGED",
                risk_level=RiskLevel.HIGH,
                finding="Potential AML/PMLA red-flag terms detected in public evidence.",
                action_required="Run enhanced KYC/AML checks and compliance escalation.",
                supporting_sources=collect_sources("pmla_aml", aml_hits),
            )
        else:
            pmla_flag = RegulatoryFlag(
                area="PMLA/AML Screening",
                status="CLEAR",
                risk_level=RiskLevel.LOW,
                finding="No AML/PMLA red flag detected from retrieved evidence.",
                action_required="No additional action required.",
                supporting_sources=collect_sources("pmla_aml"),
            )

        related_party_hits = self._keyword_hits(
            combined,
            ["section 185", "section 186", "related party", "inter-corporate loan", "cross guarantee"],
        )
        section_violation_hits = self._keyword_hits(
            related_party_hits,
            ["violation", "non-compliance", "penalty", "contravention"],
        )
        if section_violation_hits:
            companies_act_flag = RegulatoryFlag(
                area="Companies Act Section 185/186",
                status="FLAGGED",
                risk_level=RiskLevel.HIGH,
                finding="Potential Section 185/186 non-compliance language detected.",
                action_required="Verify board/shareholder approvals and statutory exposure limits immediately.",
                supporting_sources=collect_sources("companies_act_185_186", section_violation_hits),
            )
        elif related_party_hits or (promoter_profile and promoter_profile.mca_directorship_mentions >= 8):
            companies_act_flag = RegulatoryFlag(
                area="Companies Act Section 185/186",
                status="REVIEW",
                risk_level=RiskLevel.MEDIUM,
                finding="Related-party lending/inter-corporate exposure signals detected.",
                action_required="Validate Section 185/186 compliance trail and related-party transaction controls.",
                supporting_sources=collect_sources("companies_act_185_186", related_party_hits),
            )
        else:
            companies_act_flag = RegulatoryFlag(
                area="Companies Act Section 185/186",
                status="CLEAR",
                risk_level=RiskLevel.LOW,
                finding="No Section 185/186 trigger identified from retrieved evidence.",
                action_required="No additional action required.",
                supporting_sources=collect_sources("companies_act_185_186"),
            )

        flags = [rbi_flag, sebi_flag, ibc_flag, pmla_flag, companies_act_flag]
        return findings, flags

    def _query_and_build(
        self,
        category: str,
        signal_type: str,
        query: str,
        domains: Optional[Sequence[str]] = None,
        sub_agent: str = "",
        max_results: int = 5,
        prefer_news: bool = False,
    ) -> List[ResearchFinding]:
        findings: List[ResearchFinding] = []
        results = self._search_web(
            query=query,
            max_results=max_results,
            domains=domains,
            prefer_news=prefer_news,
        )
        for result in results:
            sentiment = self._analyze_sentiment(f"{result.get('title', '')} {result.get('content', '')}")
            if category in {"legal", "regulatory"} and sentiment == "neutral":
                sentiment = "negative"
            findings.append(
                self._build_finding(
                    category=category,
                    result=result,
                    sentiment=sentiment,
                    metadata={"sub_agent": sub_agent, "signal_type": signal_type},
                )
            )
        return findings

    def _search_web(
        self,
        query: str,
        max_results: int = 5,
        domains: Optional[Sequence[str]] = None,
        prefer_news: bool = False,
    ) -> List[Dict[str, Any]]:
        domains_key = ",".join(sorted([d.lower() for d in (domains or [])]))
        cache_key = (query.strip().lower(), max_results, domains_key, prefer_news)
        if cache_key in self._search_cache:
            return list(self._search_cache[cache_key])

        results: List[Dict[str, Any]] = []
        if self.use_tavily:
            results = self._tavily_search(query=query, max_results=max_results, domains=domains)

        if not results:
            results = self._duckduckgo_search(query=query, max_results=max_results, domains=domains)

        if prefer_news:
            news_results = self._search_news_google(query=query, lookback_months=24, max_results=max_results)
            results = self._merge_search_results(results, news_results, max_results=max_results)

        if domains:
            results = [item for item in results if self._matches_domain(item.get("url"), domains)]

        results = results[:max_results]
        self._search_cache[cache_key] = list(results)
        return results

    def _tavily_search(
        self,
        query: str,
        max_results: int,
        domains: Optional[Sequence[str]],
    ) -> List[Dict[str, Any]]:
        payload: Dict[str, Any] = {
            "api_key": self.tavily_api_key,
            "query": query,
            "max_results": max_results,
            "search_depth": "advanced",
            "include_answer": False,
            "include_raw_content": False,
        }
        if domains:
            payload["include_domains"] = list(domains)

        try:
            response = self.session.post(
                "https://api.tavily.com/search",
                json=payload,
                timeout=self.timeout,
            )
            if response.status_code >= 300:
                return []
            data = response.json()
        except Exception:
            return []

        results: List[Dict[str, Any]] = []
        for item in data.get("results", []):
            url = item.get("url") or ""
            date = (
                item.get("published_date")
                or item.get("published_at")
                or item.get("date")
                or self._extract_relative_date(item.get("content", ""))
            )
            results.append(
                {
                    "title": item.get("title", "").strip(),
                    "content": (item.get("content", "") or "").strip(),
                    "source": self._source_label_from_url(url),
                    "url": url,
                    "date": self._normalize_date(date),
                }
            )
        return results

    def _duckduckgo_search(
        self,
        query: str,
        max_results: int,
        domains: Optional[Sequence[str]],
    ) -> List[Dict[str, Any]]:
        try:
            response = self.session.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                timeout=self.timeout,
            )
            if response.status_code >= 300:
                return []
        except Exception:
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        results: List[Dict[str, Any]] = []
        for card in soup.select(".result"):
            link_tag = card.select_one("a.result__a")
            if not link_tag:
                continue
            raw_url = link_tag.get("href", "").strip()
            url = self._decode_duckduckgo_url(raw_url)
            if not url:
                continue
            if domains and not self._matches_domain(url, domains):
                continue
            snippet_tag = card.select_one(".result__snippet")
            snippet = (snippet_tag.get_text(" ", strip=True) if snippet_tag else "").strip()
            date = self._extract_relative_date(snippet)
            results.append(
                {
                    "title": link_tag.get_text(" ", strip=True),
                    "content": snippet,
                    "source": self._source_label_from_url(url),
                    "url": url,
                    "date": self._normalize_date(date),
                }
            )
            if len(results) >= max_results:
                break

        return results

    def _search_news_google(
        self,
        query: str,
        lookback_months: int = 24,
        max_results: int = 25,
    ) -> List[Dict[str, Any]]:
        lookback_months = max(1, lookback_months)
        q = f"{query} when:{lookback_months}m"
        try:
            response = self.session.get(
                "https://news.google.com/rss/search",
                params={"q": q, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"},
                timeout=self.timeout,
            )
            if response.status_code >= 300:
                return []
        except Exception:
            return []

        try:
            root = ET.fromstring(response.text)
        except Exception:
            return []

        minimum_date = datetime.now() - timedelta(days=30 * lookback_months)
        results: List[Dict[str, Any]] = []
        for item in root.findall(".//item"):
            title_raw = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            description = (item.findtext("description") or "").strip()

            normalized_date = self._normalize_date(pub_date)
            parsed_date = self._parse_date(normalized_date)
            if parsed_date and parsed_date < minimum_date:
                continue

            title = title_raw
            source_hint = ""
            if " - " in title_raw:
                source_hint = title_raw.split(" - ")[-1].strip()
                title = " - ".join(title_raw.split(" - ")[:-1]).strip() or title_raw

            results.append(
                {
                    "title": title,
                    "content": self._strip_html(description),
                    "source": source_hint or self._source_label_from_url(link),
                    "url": link,
                    "date": normalized_date,
                }
            )
            if len(results) >= max_results:
                break
        return results

    def _build_finding(
        self,
        category: str,
        result: Dict[str, Any],
        sentiment: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ResearchFinding:
        source = result.get("source") or self._source_label_from_url(result.get("url"))
        title = (result.get("title") or f"{category.title()} intelligence").strip()
        description = (result.get("content") or "").strip()[:700]
        url = result.get("url")
        normalized_date = self._normalize_date(result.get("date"))
        confidence = self._confidence_from_source(source=source, url=url, sentiment=sentiment)

        return ResearchFinding(
            category=category,
            title=title,
            description=description,
            sentiment=sentiment,
            source=source,
            url=url,
            date=normalized_date,
            confidence_score=confidence,
            metadata=metadata or {},
        )

    def _confidence_from_source(self, source: str, url: Optional[str], sentiment: str) -> float:
        source_key = (source or "").lower()
        domain = self._extract_domain(url).lower()

        official_domains = {
            "rbi.org.in",
            "sebi.gov.in",
            "mca.gov.in",
            "mca21.gov.in",
            "ecourts.gov.in",
            "nclt.gov.in",
            "nclat.nic.in",
            "ibbi.gov.in",
            "pib.gov.in",
            "cbic.gov.in",
            "gst.gov.in",
        }
        if any(domain.endswith(item) for item in official_domains):
            base = 0.90
        elif any(token in source_key for token in ("linkedin", "ambitionbox")):
            base = 0.76
        elif any(token in source_key for token in ("news", "india", "times", "business", "economic")):
            base = 0.74
        else:
            base = 0.70

        if sentiment == "neutral":
            base -= 0.03
        return round(max(0.45, min(0.95, base)), 3)

    def _analyze_sentiment(self, text: str) -> str:
        lowered = (text or "").lower()
        negative_keywords = {
            "fraud",
            "default",
            "npa",
            "wilful defaulter",
            "penalty",
            "investigation",
            "insolvency",
            "litigation",
            "dispute",
            "decline",
            "shutdown",
            "loss",
            "stress",
            "non-performing",
            "drt",
            "nclt",
            "cirp",
            "money laundering",
            "aml",
            "pmla",
        }
        positive_keywords = {
            "growth",
            "expansion",
            "profit",
            "improved",
            "increase",
            "record high",
            "award",
            "strong",
            "stable",
            "turnaround",
            "positive",
        }

        neg = sum(1 for kw in negative_keywords if kw in lowered)
        pos = sum(1 for kw in positive_keywords if kw in lowered)
        if neg > pos:
            return "negative"
        if pos > neg:
            return "positive"
        return "neutral"

    def _deduplicate(self, findings: List[ResearchFinding]) -> List[ResearchFinding]:
        deduped: List[ResearchFinding] = []
        seen = set()
        for finding in findings:
            key = (
                finding.category.lower().strip(),
                (finding.url or "").strip().lower(),
                finding.title.strip().lower(),
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(finding)
        return deduped

    def _top_negative_findings(self, findings: List[ResearchFinding], limit: int) -> List[ResearchFinding]:
        negatives = [item for item in findings if item.sentiment == "negative"]
        negatives = sorted(negatives, key=lambda item: item.confidence_score, reverse=True)
        return self._top_recent_findings(negatives[:limit], limit=limit)

    def _top_recent_findings(self, findings: List[ResearchFinding], limit: int) -> List[ResearchFinding]:
        def _sort_key(item: ResearchFinding) -> datetime:
            parsed = self._parse_date(item.date)
            return parsed or datetime.min

        return sorted(findings, key=_sort_key, reverse=True)[:limit]

    def _build_monthly_sentiment(
        self,
        findings: List[ResearchFinding],
        lookback_months: int,
    ) -> List[MonthlySentimentPoint]:
        lookback_months = max(1, lookback_months)
        current = datetime.now().replace(day=1)
        month_keys: List[str] = []
        cursor = current
        for _ in range(lookback_months):
            month_keys.append(cursor.strftime("%Y-%m"))
            cursor = (cursor - timedelta(days=1)).replace(day=1)
        month_keys.reverse()

        buckets: Dict[str, Dict[str, int]] = {
            key: {"positive": 0, "negative": 0, "neutral": 0} for key in month_keys
        }
        for finding in findings:
            dt = self._parse_date(finding.date)
            if not dt:
                continue
            month_key = dt.strftime("%Y-%m")
            if month_key not in buckets:
                continue
            if finding.sentiment not in {"positive", "negative", "neutral"}:
                continue
            buckets[month_key][finding.sentiment] += 1

        points: List[MonthlySentimentPoint] = []
        for key in month_keys:
            positive_count = buckets[key]["positive"]
            negative_count = buckets[key]["negative"]
            neutral_count = buckets[key]["neutral"]
            total = positive_count + negative_count + neutral_count
            net = ((positive_count - negative_count) / total) if total else 0.0
            points.append(
                MonthlySentimentPoint(
                    month=key,
                    positive_count=positive_count,
                    negative_count=negative_count,
                    neutral_count=neutral_count,
                    net_sentiment=round(net, 4),
                )
            )
        return points

    def _resolve_nic_code(self, sector: str) -> Optional[str]:
        sector_key = (sector or "").strip().lower()
        for key, value in self.SECTOR_TO_NIC.items():
            if key in sector_key:
                return value
        return None

    def _key_signal_titles(
        self,
        findings: List[ResearchFinding],
        sentiment: str,
        limit: int,
    ) -> List[str]:
        titles: List[str] = []
        seen = set()
        for finding in findings:
            if finding.sentiment != sentiment:
                continue
            title = finding.title.strip()
            key = title.lower()
            if not title or key in seen:
                continue
            seen.add(key)
            titles.append(title)
            if len(titles) >= limit:
                break
        return titles

    def _supporting_sources(self, findings: List[ResearchFinding], signal_type: str) -> List[str]:
        urls: List[str] = []
        seen = set()
        for finding in findings:
            if finding.metadata.get("signal_type") != signal_type:
                continue
            if not finding.url:
                continue
            key = finding.url.strip().lower()
            if key in seen:
                continue
            seen.add(key)
            urls.append(finding.url)
            if len(urls) >= 5:
                break
        return urls

    def _keyword_hits(self, findings: List[ResearchFinding], keywords: Sequence[str]) -> List[ResearchFinding]:
        hits: List[ResearchFinding] = []
        keyword_list = [kw.lower() for kw in keywords]
        for finding in findings:
            text = f"{finding.title} {finding.description}".lower()
            if any(keyword in text for keyword in keyword_list):
                hits.append(finding)
        return hits

    def _count_signal_mentions(
        self,
        findings: List[ResearchFinding],
        signal_type: str,
        adverse_only: bool,
    ) -> int:
        count = 0
        for finding in findings:
            if finding.metadata.get("signal_type") != signal_type:
                continue
            if adverse_only and not bool(finding.metadata.get("adverse_signal")):
                continue
            count += 1
        return count

    def _entity_tokens(self, entity_name: str) -> List[str]:
        tokens = re.findall(r"[a-z0-9]+", (entity_name or "").lower())
        cleaned = [token for token in tokens if len(token) > 2 and token not in self.ENTITY_STOPWORDS]
        if cleaned:
            return cleaned
        return tokens[:1]

    def _entity_relevance_score(self, text: str, entity_name: str) -> float:
        tokens = self._entity_tokens(entity_name)
        if not tokens:
            return 0.0

        lowered = (text or "").lower()
        matched = {
            token
            for token in tokens
            if re.search(rf"\b{re.escape(token)}\b", lowered)
        }
        coverage = len(matched) / max(1, len(tokens))

        full_name = " ".join(tokens)
        if full_name and full_name in lowered:
            coverage = max(coverage, 0.95 if len(tokens) > 1 else 1.0)

        return round(min(1.0, coverage), 4)

    def _is_adverse_promoter_signal(self, text: str, signal_type: str) -> bool:
        lowered = (text or "").lower()
        adverse_keywords_by_signal = {
            "npa": ["npa", "default", "non-performing", "overdue", "stressed asset"],
            "sebi_enforcement": ["sebi", "order", "penalty", "adjudication", "enforcement", "show cause"],
            "court_case": ["court", "petition", "litigation", "suit", "case no", "judgment"],
            "rbi_wilful_defaulter": ["wilful defaulter", "willful defaulter", "rbi defaulter"],
        }
        keywords = adverse_keywords_by_signal.get(signal_type, [])
        return any(keyword in lowered for keyword in keywords)

    def _extract_directorship_count(self, text: str) -> int:
        lowered = (text or "").lower().replace(",", "")
        patterns = [
            r"director(?:ship)?s?\s*(?:in|of)?\s*([0-9]{1,3})\s*(?:companies|company)",
            r"([0-9]{1,3})\s*directorships?\b",
            r"associated with\s*([0-9]{1,3})\s*companies",
        ]
        for pattern in patterns:
            match = re.search(pattern, lowered, flags=re.IGNORECASE)
            if not match:
                continue
            try:
                count = int(match.group(1))
            except Exception:
                continue
            if 1 <= count <= 500:
                return count
        return 0

    def _estimate_employee_count_trend(
        self,
        signals: List[EmployeeCountSignal],
    ) -> Tuple[str, Optional[float]]:
        valid_signals = [signal for signal in signals if signal.employee_count and signal.employee_count > 0]
        if len(valid_signals) < 2:
            return "unknown", None

        def _sort_key(signal: EmployeeCountSignal) -> datetime:
            return self._parse_date(signal.observed_date) or datetime.min

        ordered = sorted(valid_signals, key=_sort_key)
        first_value = float(ordered[0].employee_count or 0)
        last_value = float(ordered[-1].employee_count or 0)
        if first_value <= 0:
            return "unknown", None

        change_pct = ((last_value - first_value) / first_value) * 100.0
        if change_pct >= 5.0:
            trend = "increasing"
        elif change_pct <= -5.0:
            trend = "declining"
        else:
            trend = "stable"
        return trend, round(change_pct, 2)

    def _extract_nic_from_findings(self, findings: List[ResearchFinding]) -> Optional[str]:
        for finding in findings:
            value = self._extract_nic_code(f"{finding.title} {finding.description}")
            if value:
                return value
        return None

    def _extract_nic_code(self, text: str) -> Optional[str]:
        lowered = (text or "").lower()
        patterns = [
            r"\bnic(?:\s*code)?\s*[:\-]?\s*([0-9]{2,5}(?:[-/][0-9]{2,5})?)\b",
            r"\bnic\s*[-:]?\s*([a-z]\d{1,4})\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, lowered, flags=re.IGNORECASE)
            if not match:
                continue
            return match.group(1).upper()
        return None

    @staticmethod
    def _risk_level_from_score(score: float) -> RiskLevel:
        if score >= 85:
            return RiskLevel.CRITICAL
        if score >= 55:
            return RiskLevel.HIGH
        if score >= 30:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    def _infer_case_type(self, text: str, signal_type: str) -> str:
        lowered = (text or "").lower()
        if any(token in lowered for token in ("criminal", "ipc", "f.i.r", "fir", "arrest", "charge sheet")):
            return "criminal"
        if any(token in lowered for token in ("civil", "money suit", "commercial suit", "recovery suit")):
            return "civil"
        if signal_type in {"nclt_nclat", "drt", "gst_dispute"}:
            return "civil"
        return "civil"

    def _extract_employee_count(self, text: str) -> Optional[int]:
        normalized = (text or "").replace(",", "")
        patterns = [
            r"([0-9]{2,7})\+?\s+employees",
            r"employees\s*[:\-]?\s*([0-9]{2,7})",
            r"team\s+of\s+([0-9]{2,7})",
        ]
        for pattern in patterns:
            match = re.search(pattern, normalized, flags=re.IGNORECASE)
            if not match:
                continue
            try:
                value = int(match.group(1))
            except Exception:
                continue
            if 10 <= value <= 5000000:
                return value
        return None

    def _extract_amount_inr(self, text: str) -> float:
        lowered = (text or "").lower()

        currency_pattern = re.compile(
            r"(?:₹|rs\.?|inr)\s*([0-9]+(?:,[0-9]{2,3})*(?:\.[0-9]+)?)\s*(crore|cr|lakh|lakhs|million|mn|billion|bn)?",
            flags=re.IGNORECASE,
        )
        plain_pattern = re.compile(
            r"([0-9]+(?:\.[0-9]+)?)\s*(crore|cr|lakh|lakhs|million|mn|billion|bn)\b",
            flags=re.IGNORECASE,
        )

        for pattern in (currency_pattern, plain_pattern):
            match = pattern.search(lowered)
            if not match:
                continue
            value_raw = match.group(1).replace(",", "")
            unit = (match.group(2) or "").lower()
            try:
                value = float(value_raw)
            except Exception:
                continue

            multiplier = 1.0
            if unit in {"crore", "cr"}:
                multiplier = 10000000.0
            elif unit in {"lakh", "lakhs"}:
                multiplier = 100000.0
            elif unit in {"million", "mn"}:
                multiplier = 1000000.0
            elif unit in {"billion", "bn"}:
                multiplier = 1000000000.0
            return value * multiplier
        return 0.0

    def _merge_search_results(
        self,
        primary: List[Dict[str, Any]],
        secondary: List[Dict[str, Any]],
        max_results: int,
    ) -> List[Dict[str, Any]]:
        merged: List[Dict[str, Any]] = []
        seen = set()
        for collection in (primary, secondary):
            for result in collection:
                key = ((result.get("url") or "").strip().lower(), (result.get("title") or "").strip().lower())
                if key in seen:
                    continue
                seen.add(key)
                merged.append(result)
                if len(merged) >= max_results:
                    return merged
        return merged

    @staticmethod
    def _strip_html(text: str) -> str:
        if not text:
            return ""
        return BeautifulSoup(text, "html.parser").get_text(" ", strip=True)

    def _decode_duckduckgo_url(self, url: str) -> str:
        if not url:
            return ""
        parsed = urlparse(url)
        if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
            target = parse_qs(parsed.query).get("uddg", [])
            if target:
                return unquote(target[0])
        return url

    def _source_label_from_url(self, url: Optional[str]) -> str:
        domain = self._extract_domain(url)
        return domain if domain else "web"

    def _extract_domain(self, url: Optional[str]) -> str:
        if not url:
            return ""
        try:
            parsed = urlparse(url)
            host = parsed.netloc.lower().strip()
            if host.startswith("www."):
                host = host[4:]
            return host
        except Exception:
            return ""

    def _matches_domain(self, url: Optional[str], allowed_domains: Sequence[str]) -> bool:
        domain = self._extract_domain(url)
        if not domain:
            return False
        allowed = [item.lower().strip() for item in allowed_domains]
        return any(domain == item or domain.endswith(f".{item}") for item in allowed)

    def _extract_relative_date(self, text: str) -> Optional[str]:
        lowered = (text or "").lower()
        match = re.search(r"(\d+)\s+(day|days|week|weeks|month|months|year|years)\s+ago", lowered)
        if not match:
            return None
        value = int(match.group(1))
        unit = match.group(2)
        now = datetime.now()
        if "day" in unit:
            dt = now - timedelta(days=value)
        elif "week" in unit:
            dt = now - timedelta(weeks=value)
        elif "month" in unit:
            dt = now - timedelta(days=value * 30)
        else:
            dt = now - timedelta(days=value * 365)
        return dt.date().isoformat()

    def _normalize_date(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date().isoformat()
        text = str(value).strip()
        if not text:
            return None

        try:
            if text.endswith("Z"):
                text = text[:-1] + "+00:00"
            parsed = datetime.fromisoformat(text)
            return parsed.date().isoformat()
        except Exception:
            pass

        for fmt in ("%a, %d %b %Y %H:%M:%S %Z", "%a, %d %b %Y %H:%M:%S %z", "%Y-%m-%d"):
            try:
                parsed = datetime.strptime(text, fmt)
                return parsed.date().isoformat()
            except Exception:
                continue

        try:
            parsed = parsedate_to_datetime(text)
            return parsed.date().isoformat()
        except Exception:
            pass
        return None

    def _parse_date(self, value: Optional[str]) -> Optional[datetime]:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value)
        except Exception:
            pass
        try:
            return datetime.strptime(value, "%Y-%m-%d")
        except Exception:
            return None

    def generate_sentiment_timeline(
        self,
        findings: List[ResearchFinding],
        financial_data: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        timeline: List[Dict[str, Any]] = []
        dated_findings = [item for item in findings if item.date]
        dated_findings = sorted(
            dated_findings,
            key=lambda item: item.date or "",
            reverse=True,
        )
        for finding in dated_findings[:12]:
            timeline.append(
                {
                    "date": finding.date,
                    "event": finding.title,
                    "sentiment": finding.sentiment,
                    "category": finding.category,
                    "impact": "High" if finding.sentiment == "negative" else "Medium",
                }
            )
        return timeline
