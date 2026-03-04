from datetime import datetime
from typing import Any, Dict, List, Optional

import requests

from config import settings
from models import ResearchFinding


class ResearchAgent:
    """
    Multi-agent research orchestrator:
    promoter, company, sector, legal, and regulatory intelligence.
    """

    def __init__(self):
        self.tavily_api_key = settings.tavily_api_key
        self.use_tavily = bool(self.tavily_api_key)

    def research_company(
        self,
        company_name: str,
        promoter_name: Optional[str] = None,
        sector: Optional[str] = None,
        include_regulatory: bool = True,
    ) -> List[ResearchFinding]:
        findings: List[ResearchFinding] = []

        if promoter_name:
            findings.extend(self._research_promoter(promoter_name))

        findings.extend(self._research_company_news(company_name))

        if sector:
            findings.extend(self._research_sector(sector))

        findings.extend(self._research_legal(company_name, promoter_name))

        if include_regulatory and sector:
            findings.extend(self._research_regulatory(sector, company_name))

        return self._deduplicate(findings)

    def _research_promoter(self, promoter_name: str) -> List[ResearchFinding]:
        queries = [
            f"{promoter_name} NPA bank default",
            f"{promoter_name} SEBI enforcement order",
            f"{promoter_name} court case fraud",
            f"{promoter_name} wilful defaulter RBI list",
        ]
        findings: List[ResearchFinding] = []
        for query in queries:
            for result in self._web_search(query, max_results=3):
                sentiment = self._analyze_sentiment(result.get("content", ""))
                findings.append(
                    self._build_finding(
                        category="promoter",
                        result=result,
                        sentiment=sentiment,
                    )
                )
        return findings[:8]

    def _research_company_news(self, company_name: str) -> List[ResearchFinding]:
        queries = [
            f"{company_name} latest news",
            f"{company_name} expansion closure litigation",
            f"{company_name} employee attrition",
        ]
        findings: List[ResearchFinding] = []
        for query in queries:
            for result in self._web_search(query, max_results=4):
                sentiment = self._analyze_sentiment(result.get("content", ""))
                findings.append(
                    self._build_finding(
                        category="company",
                        result=result,
                        sentiment=sentiment,
                    )
                )
        return findings[:10]

    def _research_sector(self, sector: str) -> List[ResearchFinding]:
        queries = [
            f"{sector} sector India RBI circular",
            f"{sector} NPA trend India",
            f"{sector} policy change India ministry",
        ]
        findings: List[ResearchFinding] = []
        for query in queries:
            for result in self._web_search(query, max_results=3):
                sentiment = self._analyze_sentiment(result.get("content", ""))
                findings.append(
                    self._build_finding(
                        category="sector",
                        result=result,
                        sentiment=sentiment,
                    )
                )
        return findings[:6]

    def _research_legal(
        self,
        company_name: str,
        promoter_name: Optional[str] = None,
    ) -> List[ResearchFinding]:
        queries = [
            f"{company_name} eCourts case status",
            f"{company_name} NCLT CIRP DRT proceeding",
        ]
        if promoter_name:
            queries.append(f"{promoter_name} criminal civil litigation")

        findings: List[ResearchFinding] = []
        for query in queries:
            for result in self._web_search(query, max_results=3):
                sentiment = self._analyze_sentiment(result.get("content", ""))
                findings.append(
                    self._build_finding(
                        category="legal",
                        result=result,
                        sentiment=sentiment if sentiment != "neutral" else "negative",
                    )
                )
        return findings[:6]

    def _research_regulatory(self, sector: str, company_name: str) -> List[ResearchFinding]:
        queries = [
            f"RBI master direction {sector}",
            f"SEBI disclosure requirement {company_name}",
            f"PMLA AML warning {company_name}",
        ]
        findings: List[ResearchFinding] = []
        for query in queries:
            for result in self._web_search(query, max_results=2):
                sentiment = self._analyze_sentiment(result.get("content", ""))
                findings.append(
                    self._build_finding(
                        category="regulatory",
                        result=result,
                        sentiment=sentiment,
                    )
                )
        return findings[:5]

    def _web_search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        if self.use_tavily:
            results = self._tavily_search(query, max_results)
            if results:
                return results
        return self._mock_search(query, max_results)

    def _tavily_search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        try:
            payload = {
                "api_key": self.tavily_api_key,
                "query": query,
                "max_results": max_results,
                "search_depth": "advanced",
            }
            response = requests.post(
                "https://api.tavily.com/search",
                json=payload,
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json()
                return data.get("results", [])
        except Exception:
            pass
        return []

    def _mock_search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        lower_query = query.lower()
        date = datetime.now().strftime("%Y-%m-%d")

        templates: List[Dict[str, Any]] = []
        if "npa" in lower_query or "defaulter" in lower_query:
            templates.append(
                {
                    "title": "Linked entity exposure reported in banking disclosures",
                    "content": "A promoter-linked entity reported delayed repayments and NPA watchlist status.",
                    "source": "Public Banking Disclosure",
                    "url": "https://example.com/promoter-risk",
                    "date": date,
                }
            )
        elif "ecourts" in lower_query or "nclt" in lower_query or "drt" in lower_query:
            templates.append(
                {
                    "title": "Litigation record found in public legal databases",
                    "content": "Pending civil proceedings and debt recovery mentions require legal diligence.",
                    "source": "Legal Intelligence Search",
                    "url": "https://example.com/legal-risk",
                    "date": date,
                }
            )
        elif "rbi" in lower_query or "sebi" in lower_query or "pmla" in lower_query:
            templates.append(
                {
                    "title": "Regulatory update with sector compliance impact",
                    "content": "Recent circular indicates tighter compliance expectations for the sector.",
                    "source": "Regulatory Intelligence Feed",
                    "url": "https://example.com/regulatory-update",
                    "date": date,
                }
            )
        elif "attrition" in lower_query:
            templates.append(
                {
                    "title": "Workforce trends indicate rising attrition in recent quarters",
                    "content": "Employee movement appears elevated and may affect operational continuity.",
                    "source": "Workforce Signal",
                    "url": "https://example.com/workforce",
                    "date": date,
                }
            )
        elif "sector" in lower_query or "policy" in lower_query:
            templates.append(
                {
                    "title": "Sector outlook shows moderate headwinds with policy sensitivity",
                    "content": "Sector growth remains positive, but input-cost pressure and policy changes add risk.",
                    "source": "Sector Report",
                    "url": "https://example.com/sector-outlook",
                    "date": date,
                }
            )
        else:
            templates.append(
                {
                    "title": "Recent business updates for the company",
                    "content": "Company operations remain active with mixed growth and margin indicators.",
                    "source": "Market Intelligence",
                    "url": "https://example.com/company-update",
                    "date": date,
                }
            )

        return templates[:max_results]

    def _build_finding(
        self,
        category: str,
        result: Dict[str, Any],
        sentiment: str,
    ) -> ResearchFinding:
        source = result.get("source", "Web Search")
        return ResearchFinding(
            category=category,
            title=result.get("title", f"{category.title()} intelligence"),
            description=(result.get("content", "") or "")[:500],
            sentiment=sentiment,
            source=source,
            url=result.get("url"),
            date=result.get("date"),
            confidence_score=self._confidence_from_source(source, sentiment),
        )

    def _confidence_from_source(self, source: str, sentiment: str) -> float:
        source_key = source.lower()
        if "regulatory" in source_key or "banking disclosure" in source_key:
            base = 0.82
        elif "legal" in source_key:
            base = 0.78
        elif "sector" in source_key:
            base = 0.75
        else:
            base = 0.70

        if sentiment == "neutral":
            base -= 0.03
        return max(0.4, min(0.95, base))

    def _analyze_sentiment(self, text: str) -> str:
        negative_keywords = [
            "fraud",
            "scam",
            "default",
            "npa",
            "loss",
            "decline",
            "closure",
            "bankruptcy",
            "insolvency",
            "litigation",
            "dispute",
            "penalty",
            "violation",
            "investigation",
            "stress",
            "headwind",
        ]
        positive_keywords = [
            "growth",
            "profit",
            "expansion",
            "improved",
            "strong",
            "positive",
            "stable",
            "award",
            "increase",
        ]
        lowered = (text or "").lower()
        neg_count = sum(1 for word in negative_keywords if word in lowered)
        pos_count = sum(1 for word in positive_keywords if word in lowered)
        if neg_count > pos_count:
            return "negative"
        if pos_count > neg_count:
            return "positive"
        return "neutral"

    def _deduplicate(self, findings: List[ResearchFinding]) -> List[ResearchFinding]:
        deduped: List[ResearchFinding] = []
        seen = set()
        for finding in findings:
            key = (finding.category, finding.title.strip().lower())
            if key in seen:
                continue
            seen.add(key)
            deduped.append(finding)
        return deduped

    def generate_sentiment_timeline(
        self,
        findings: List[ResearchFinding],
        financial_data: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        timeline: List[Dict[str, Any]] = []
        dated_findings = [item for item in findings if item.date]
        dated_findings.sort(key=lambda item: item.date or "", reverse=True)

        for finding in dated_findings[:10]:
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
