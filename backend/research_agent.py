from typing import List, Dict, Any
import requests
from datetime import datetime
from models import ResearchFinding, RiskLevel
from config import settings

class ResearchAgent:
    """
    Multi-Agent Research System for secondary intelligence gathering
    Specialized agents for Promoter, Company, Sector, and Legal research
    """
    
    def __init__(self):
        self.tavily_api_key = settings.tavily_api_key
        self.use_tavily = bool(self.tavily_api_key)
    
    def research_company(
        self, 
        company_name: str, 
        promoter_name: str = None,
        sector: str = None
    ) -> List[ResearchFinding]:
        """
        Orchestrate all research agents
        """
        findings = []
        
        # Promoter Intelligence
        if promoter_name:
            findings.extend(self._research_promoter(promoter_name))
        
        # Company Intelligence
        findings.extend(self._research_company_news(company_name))
        
        # Sector Intelligence
        if sector:
            findings.extend(self._research_sector(sector))
        
        # Legal Intelligence
        findings.extend(self._research_legal(company_name, promoter_name))
        
        return findings
    
    def _research_promoter(self, promoter_name: str) -> List[ResearchFinding]:
        """Promoter Intelligence Agent"""
        findings = []
        
        # Search for negative news
        queries = [
            f"{promoter_name} fraud",
            f"{promoter_name} defaulter NPA",
            f"{promoter_name} SEBI enforcement",
            f"{promoter_name} wilful defaulter"
        ]
        
        for query in queries:
            results = self._web_search(query, max_results=3)
            for result in results:
                # Analyze sentiment
                sentiment = self._analyze_sentiment(result.get('content', ''))
                
                if sentiment == 'negative':
                    findings.append(ResearchFinding(
                        category="promoter",
                        title=result.get('title', 'Promoter-related finding'),
                        description=result.get('content', '')[:500],
                        sentiment=sentiment,
                        source=result.get('source', 'Web Search'),
                        url=result.get('url'),
                        date=result.get('date'),
                        confidence_score=0.8
                    ))
        
        return findings
    
    def _research_company_news(self, company_name: str) -> List[ResearchFinding]:
        """Company Intelligence Agent"""
        findings = []
        
        queries = [
            f"{company_name} news latest",
            f"{company_name} financial performance",
            f"{company_name} expansion closure",
        ]
        
        for query in queries:
            results = self._web_search(query, max_results=5)
            for result in results:
                sentiment = self._analyze_sentiment(result.get('content', ''))
                
                findings.append(ResearchFinding(
                    category="company",
                    title=result.get('title', 'Company news'),
                    description=result.get('content', '')[:500],
                    sentiment=sentiment,
                    source=result.get('source', 'Web Search'),
                    url=result.get('url'),
                    date=result.get('date'),
                    confidence_score=0.7
                ))
        
        return findings[:10]  # Limit to top 10
    
    def _research_sector(self, sector: str) -> List[ResearchFinding]:
        """Sector Intelligence Agent"""
        findings = []
        
        queries = [
            f"{sector} sector India RBI circular",
            f"{sector} industry outlook India",
            f"{sector} sector NPA trends",
        ]
        
        for query in queries:
            results = self._web_search(query, max_results=3)
            for result in results:
                sentiment = self._analyze_sentiment(result.get('content', ''))
                
                findings.append(ResearchFinding(
                    category="sector",
                    title=result.get('title', 'Sector intelligence'),
                    description=result.get('content', '')[:500],
                    sentiment=sentiment,
                    source=result.get('source', 'Web Search'),
                    url=result.get('url'),
                    date=result.get('date'),
                    confidence_score=0.75
                ))
        
        return findings[:5]
    
    def _research_legal(self, company_name: str, promoter_name: str = None) -> List[ResearchFinding]:
        """Legal Intelligence Agent"""
        findings = []
        
        queries = [
            f"{company_name} court case litigation",
            f"{company_name} NCLT proceedings",
        ]
        
        if promoter_name:
            queries.append(f"{promoter_name} legal case")
        
        for query in queries:
            results = self._web_search(query, max_results=3)
            for result in results:
                # Legal findings are typically negative
                findings.append(ResearchFinding(
                    category="legal",
                    title=result.get('title', 'Legal finding'),
                    description=result.get('content', '')[:500],
                    sentiment='negative',
                    source=result.get('source', 'Web Search'),
                    url=result.get('url'),
                    date=result.get('date'),
                    confidence_score=0.7
                ))
        
        return findings[:5]
    
    def _web_search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Perform web search using Tavily or fallback"""
        if self.use_tavily:
            return self._tavily_search(query, max_results)
        else:
            return self._mock_search(query, max_results)
    
    def _tavily_search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search using Tavily API"""
        try:
            url = "https://api.tavily.com/search"
            payload = {
                "api_key": self.tavily_api_key,
                "query": query,
                "max_results": max_results,
                "search_depth": "advanced"
            }
            
            response = requests.post(url, json=payload, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get('results', [])
        except Exception as e:
            print(f"Tavily search error: {e}")
        
        return []
    
    def _mock_search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Mock search results for demo purposes"""
        # Return mock data for demonstration
        mock_results = []
        
        if 'fraud' in query.lower() or 'defaulter' in query.lower():
            mock_results.append({
                'title': f'No adverse findings for {query.split()[0]}',
                'content': 'Search completed. No significant negative records found in public databases.',
                'source': 'Public Records Search',
                'url': 'https://example.com',
                'date': datetime.now().strftime('%Y-%m-%d')
            })
        elif 'sector' in query.lower():
            mock_results.append({
                'title': f'Sector Analysis: {query.split()[0]}',
                'content': 'Industry showing moderate growth with stable regulatory environment.',
                'source': 'Industry Report',
                'url': 'https://example.com',
                'date': datetime.now().strftime('%Y-%m-%d')
            })
        else:
            mock_results.append({
                'title': f'Recent developments: {query.split()[0]}',
                'content': 'Company continues operations with normal business activities.',
                'source': 'News Search',
                'url': 'https://example.com',
                'date': datetime.now().strftime('%Y-%m-%d')
            })
        
        return mock_results[:max_results]
    
    def _analyze_sentiment(self, text: str) -> str:
        """Simple sentiment analysis"""
        negative_keywords = [
            'fraud', 'scam', 'default', 'npa', 'loss', 'decline', 'closure',
            'bankruptcy', 'insolvency', 'litigation', 'dispute', 'penalty',
            'violation', 'arrested', 'investigation', 'seized'
        ]
        
        positive_keywords = [
            'growth', 'profit', 'expansion', 'award', 'achievement', 'success',
            'increase', 'improved', 'strong', 'positive', 'excellent'
        ]
        
        text_lower = text.lower()
        
        negative_count = sum(1 for word in negative_keywords if word in text_lower)
        positive_count = sum(1 for word in positive_keywords if word in text_lower)
        
        if negative_count > positive_count:
            return 'negative'
        elif positive_count > negative_count:
            return 'positive'
        else:
            return 'neutral'
    
    def generate_sentiment_timeline(
        self, 
        findings: List[ResearchFinding],
        financial_data: List[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Generate timeline of events mapped to financial performance"""
        timeline = []
        
        # Sort findings by date
        dated_findings = [f for f in findings if f.date]
        dated_findings.sort(key=lambda x: x.date or '', reverse=True)
        
        for finding in dated_findings[:10]:  # Top 10 recent events
            timeline_entry = {
                'date': finding.date,
                'event': finding.title,
                'sentiment': finding.sentiment,
                'category': finding.category,
                'impact': 'High' if finding.sentiment == 'negative' else 'Medium'
            }
            timeline.append(timeline_entry)
        
        return timeline
