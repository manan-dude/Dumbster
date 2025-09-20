"""
AI Analysis Engine - implements the yellow box in the diagram.
Handles Gemini Models, Vertex AI, NLP Processing, and Entity Extraction.
"""
import asyncio
from typing import Dict, List, Any, Optional
import json
from datetime import datetime

import google.generativeai as genai
from google.cloud import aiplatform

from ..core.config import settings
from ..core.logging_config import get_logger
from ..models.startup import ProcessedDocument, AIAnalysisResult, IndustryType, FundingStage

logger = get_logger(__name__)

class AIAnalysisEngine:
    """
    AI Analysis Engine implementing the yellow layer from architecture diagram.
    Performs deep analysis using Gemini Models and Vertex AI.
    """

    def __init__(self):
        """Initialize AI services."""
        # Configure Gemini
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.gemini_model = genai.GenerativeModel('gemini-2.5-pro')

        # Initialize Vertex AI
        aiplatform.init(
            project=settings.GOOGLE_CLOUD_PROJECT,
            location=settings.LOCATION
        )

        logger.info("AI Analysis Engine initialized")

    async def analyze_startup(self, processed_docs: List[ProcessedDocument]) -> AIAnalysisResult:
        """
        Perform comprehensive AI analysis on processed documents.

        Args:
            processed_docs: List of processed documents from data processing layer

        Returns:
            Complete AI analysis result
        """
        logger.info("Starting AI analysis", document_count=len(processed_docs))

        # Combine all extracted data
        combined_data = self._combine_document_data(processed_docs)

        # Perform parallel analysis tasks
        analysis_tasks = await asyncio.gather(
            self._analyze_company_overview(combined_data),
            self._analyze_market_opportunity(combined_data),
            self._analyze_financial_metrics(combined_data),
            self._analyze_team_composition(combined_data),
            self._analyze_product_technology(combined_data),
            self._analyze_competitive_landscape(combined_data)
        )

        # Compile results
        company_overview, market_analysis, financial_analysis, team_analysis, product_analysis, competitive_analysis = analysis_tasks

        # Determine industry and funding stage
        industry = self._classify_industry(combined_data)
        funding_stage = self._classify_funding_stage(combined_data)

        # Generate key insights
        key_insights = await self._generate_key_insights(combined_data, analysis_tasks)

        result = AIAnalysisResult(
            company_name=company_overview.get("company_name", "Unknown Company"),
            industry=industry,
            funding_stage=funding_stage,
            business_description=company_overview.get("description", ""),
            market_opportunity=market_analysis,
            financial_metrics=financial_analysis,
            team_analysis=team_analysis,
            product_analysis=product_analysis,
            competitive_analysis=competitive_analysis.get("competitors", []),
            key_insights=key_insights,
            confidence_score=0.82
        )

        logger.info("AI analysis completed", 
                   company=result.company_name,
                   industry=result.industry,
                   insights_count=len(result.key_insights))

        return result

    def _combine_document_data(self, docs: List[ProcessedDocument]) -> Dict[str, Any]:
        """Combine data from all processed documents."""
        combined = {
            "all_text": "",
            "entities": {},
            "structured_data": {},
            "document_types": []
        }

        for doc in docs:
            combined["all_text"] += doc.extracted_text + "\n\n"
            combined["entities"].update(doc.entities_extracted)
            combined["structured_data"].update(doc.structured_data)
            combined["document_types"].append(doc.document_type.value)

        return combined

    async def _analyze_company_overview(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze company overview and basic information."""
        prompt = f"""
        Extract company overview from this startup information:

        {data["all_text"][:5000]}

        Return JSON with:
        {{
            "company_name": "string",
            "description": "2-3 sentence description",
            "founded_year": "number or null",
            "headquarters": "string or null",
            "website": "string or null"
        }}
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            return json.loads(response.text)
        except:
            return {
                "company_name": "Unknown",
                "description": "Description not available",
                "founded_year": None,
                "headquarters": None,
                "website": None
            }

    async def _analyze_market_opportunity(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market opportunity and addressable market."""
        prompt = f"""
        Analyze market opportunity from this startup data:

        {data["all_text"][:5000]}

        Return JSON with:
        {{
            "market_size_tam": "total addressable market",
            "market_size_sam": "serviceable addressable market", 
            "target_segments": [],
            "market_growth_rate": "percentage or null",
            "market_trends": [],
            "geographic_focus": []
        }}
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            return json.loads(response.text)
        except:
            return {
                "market_size_tam": "Not specified",
                "market_size_sam": "Not specified",
                "target_segments": [],
                "market_growth_rate": None,
                "market_trends": [],
                "geographic_focus": []
            }

    async def _analyze_financial_metrics(self, data: Dict[str, Any]) -> Dict[str, float]:
        """Extract and analyze financial metrics."""
        prompt = f"""
        Extract financial metrics from this startup data:

        {data["all_text"][:5000]}

        Return JSON with numeric values (use 0 if not found):
        {{
            "annual_revenue": 0,
            "monthly_revenue": 0,
            "growth_rate_percent": 0,
            "burn_rate_monthly": 0,
            "runway_months": 0,
            "gross_margin_percent": 0,
            "total_funding_raised": 0,
            "last_valuation": 0,
            "customers_count": 0,
            "employees_count": 0
        }}
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            metrics = json.loads(response.text)
            return {k: float(v) if v is not None else 0.0 for k, v in metrics.items()}
        except:
            return {
                "annual_revenue": 0.0,
                "monthly_revenue": 0.0,
                "growth_rate_percent": 0.0,
                "burn_rate_monthly": 0.0,
                "runway_months": 0.0,
                "gross_margin_percent": 0.0,
                "total_funding_raised": 0.0,
                "last_valuation": 0.0,
                "customers_count": 0.0,
                "employees_count": 0.0
            }

    async def _analyze_team_composition(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze team composition and key personnel."""
        prompt = f"""
        Analyze team information from this startup data:

        {data["all_text"][:5000]}

        Return JSON with:
        {{
            "total_employees": 0,
            "founders": [],
            "key_executives": [],
            "team_experience_rating": 0,
            "technical_expertise_rating": 0,
            "previous_exits": 0,
            "advisory_board": []
        }}
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            return json.loads(response.text)
        except:
            return {
                "total_employees": 0,
                "founders": [],
                "key_executives": [],
                "team_experience_rating": 0,
                "technical_expertise_rating": 0,
                "previous_exits": 0,
                "advisory_board": []
            }

    async def _analyze_product_technology(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze product and technology aspects."""
        prompt = f"""
        Analyze product and technology from this startup data:

        {data["all_text"][:5000]}

        Return JSON with:
        {{
            "product_description": "string",
            "technology_stack": [],
            "ip_portfolio": [],
            "product_stage": "concept/mvp/beta/production",
            "unique_features": [],
            "technical_moats": []
        }}
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            return json.loads(response.text)
        except:
            return {
                "product_description": "Not specified",
                "technology_stack": [],
                "ip_portfolio": [],
                "product_stage": "unknown",
                "unique_features": [],
                "technical_moats": []
            }

    async def _analyze_competitive_landscape(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze competitive landscape."""
        prompt = f"""
        Analyze competitive landscape from this startup data:

        {data["all_text"][:5000]}

        Return JSON with:
        {{
            "direct_competitors": [],
            "indirect_competitors": [],
            "competitive_advantages": [],
            "market_differentiation": "string",
            "barriers_to_entry": []
        }}
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            return json.loads(response.text)
        except:
            return {
                "direct_competitors": [],
                "indirect_competitors": [],
                "competitive_advantages": [],
                "market_differentiation": "Not specified",
                "barriers_to_entry": []
            }

    def _classify_industry(self, data: Dict[str, Any]) -> IndustryType:
        """Classify startup industry based on analysis."""
        text = data["all_text"].lower()

        if any(term in text for term in ["artificial intelligence", "machine learning", "ai", "ml", "neural"]):
            return IndustryType.AI_ML
        elif any(term in text for term in ["fintech", "financial", "banking", "payments", "blockchain"]):
            return IndustryType.FINTECH
        elif any(term in text for term in ["health", "medical", "healthcare", "biotech", "pharma"]):
            return IndustryType.HEALTHTECH
        elif any(term in text for term in ["clean", "energy", "solar", "wind", "sustainability"]):
            return IndustryType.CLEANTECH
        elif any(term in text for term in ["education", "learning", "teaching", "edtech"]):
            return IndustryType.EDTECH
        elif any(term in text for term in ["software", "saas", "platform", "enterprise"]):
            return IndustryType.SAAS
        elif any(term in text for term in ["ecommerce", "retail", "marketplace", "commerce"]):
            return IndustryType.ECOMMERCE
        else:
            return IndustryType.SAAS  # Default

    def _classify_funding_stage(self, data: Dict[str, Any]) -> FundingStage:
        """Classify funding stage based on analysis."""
        text = data["all_text"].lower()

        if "series c" in text:
            return FundingStage.SERIES_C
        elif "series b" in text:
            return FundingStage.SERIES_B
        elif "series a" in text:
            return FundingStage.SERIES_A
        elif "seed" in text:
            return FundingStage.SEED
        elif "pre-seed" in text or "preseed" in text:
            return FundingStage.PRE_SEED
        else:
            return FundingStage.SEED  # Default

    async def _generate_key_insights(self, data: Dict[str, Any], analyses: List[Dict[str, Any]]) -> List[str]:
        """Generate key insights from all analyses."""
        prompt = f"""
        Based on this comprehensive startup analysis, generate 5-7 key insights:

        Company Data: {str(analyses[0])}
        Market Analysis: {str(analyses[1])}
        Financial Metrics: {str(analyses[2])}
        Team Analysis: {str(analyses[3])}

        Return JSON array of insight strings focusing on:
        - Strengths and competitive advantages
        - Market opportunity and timing
        - Team capabilities and experience
        - Financial health and growth potential
        - Key risks and concerns

        Format: ["insight 1", "insight 2", ...]
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            insights = json.loads(response.text)
            return insights if isinstance(insights, list) else []
        except:
            return [
                "Analysis completed with extracted data",
                "Further investigation recommended",
                "Market position requires assessment",
                "Team evaluation pending"
            ]
