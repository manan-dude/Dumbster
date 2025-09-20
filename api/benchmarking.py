"""
Benchmarking Module - implements the left pink box in the diagram.
Handles Industry Comparison, Financial Multiples, Market Data, and Peer Analysis.
"""
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json

from google.cloud import bigquery
import pandas as pd

from ..core.config import settings
from ..core.logging_config import get_logger
from ..models.startup import AIAnalysisResult, BenchmarkingResult, IndustryType, FundingStage

logger = get_logger(__name__)

class BenchmarkingModule:
    """
    Benchmarking Module implementing the left pink layer from architecture diagram.
    Performs industry comparison and financial multiples analysis using BigQuery.
    """

    def __init__(self):
        """Initialize BigQuery client and benchmarking data."""
        self.bigquery_client = bigquery.Client(project=settings.GOOGLE_CLOUD_PROJECT)
        self.dataset_id = settings.BIGQUERY_DATASET
        self.table_id = settings.BIGQUERY_TABLE

        # Industry benchmark data (would normally come from BigQuery)
        self.industry_benchmarks = {
            IndustryType.AI_ML: {
                "avg_revenue_multiple": 18.5,
                "median_revenue_multiple": 15.2,
                "avg_growth_rate": 185.0,
                "avg_gross_margin": 75.0,
                "avg_burn_multiple": 2.3,
                "sample_size": 234
            },
            IndustryType.FINTECH: {
                "avg_revenue_multiple": 14.8,
                "median_revenue_multiple": 12.1,
                "avg_growth_rate": 210.0,
                "avg_gross_margin": 68.0,
                "avg_burn_multiple": 2.8,
                "sample_size": 187
            },
            IndustryType.HEALTHTECH: {
                "avg_revenue_multiple": 9.8,
                "median_revenue_multiple": 8.2,
                "avg_growth_rate": 125.0,
                "avg_gross_margin": 71.0,
                "avg_burn_multiple": 3.1,
                "sample_size": 156
            },
            IndustryType.SAAS: {
                "avg_revenue_multiple": 12.3,
                "median_revenue_multiple": 10.8,
                "avg_growth_rate": 165.0,
                "avg_gross_margin": 78.0,
                "avg_burn_multiple": 2.1,
                "sample_size": 312
            }
        }

        logger.info("Benchmarking Module initialized with BigQuery")

    async def benchmark_startup(self, analysis_result: AIAnalysisResult) -> BenchmarkingResult:
        """
        Perform comprehensive benchmarking analysis.

        Args:
            analysis_result: AI analysis result from the analysis engine

        Returns:
            Complete benchmarking results
        """
        logger.info("Starting benchmarking analysis", 
                   company=analysis_result.company_name,
                   industry=analysis_result.industry)

        # Run benchmarking tasks in parallel
        benchmark_tasks = await asyncio.gather(
            self._perform_industry_comparison(analysis_result),
            self._calculate_financial_multiples(analysis_result),
            self._gather_market_data(analysis_result),
            self._perform_peer_analysis(analysis_result)
        )

        industry_comparison, financial_multiples, market_data, peer_analysis = benchmark_tasks

        # Calculate percentile rankings
        percentile_rankings = self._calculate_percentile_rankings(analysis_result, industry_comparison)

        result = BenchmarkingResult(
            industry_comparison=industry_comparison,
            financial_multiples=financial_multiples,
            market_data=market_data,
            peer_analysis=peer_analysis,
            percentile_rankings=percentile_rankings
        )

        logger.info("Benchmarking completed", 
                   revenue_multiple=financial_multiples.get("revenue_multiple", 0),
                   industry_percentile=percentile_rankings.get("revenue_percentile", 0))

        return result

    async def _perform_industry_comparison(self, analysis: AIAnalysisResult) -> Dict[str, float]:
        """Compare startup metrics against industry averages."""
        industry_data = self.industry_benchmarks.get(analysis.industry, self.industry_benchmarks[IndustryType.SAAS])

        startup_metrics = analysis.financial_metrics

        comparison = {
            "industry_avg_growth": industry_data["avg_growth_rate"],
            "startup_growth": startup_metrics.get("growth_rate_percent", 0),
            "growth_vs_industry": startup_metrics.get("growth_rate_percent", 0) - industry_data["avg_growth_rate"],

            "industry_avg_margin": industry_data["avg_gross_margin"],
            "startup_margin": startup_metrics.get("gross_margin_percent", 0),
            "margin_vs_industry": startup_metrics.get("gross_margin_percent", 0) - industry_data["avg_gross_margin"],

            "industry_sample_size": industry_data["sample_size"]
        }

        return comparison

    async def _calculate_financial_multiples(self, analysis: AIAnalysisResult) -> Dict[str, float]:
        """Calculate financial multiples and ratios."""
        metrics = analysis.financial_metrics
        industry_data = self.industry_benchmarks.get(analysis.industry, self.industry_benchmarks[IndustryType.SAAS])

        # Calculate revenue multiple (assuming some valuation)
        annual_revenue = metrics.get("annual_revenue", 0)
        estimated_valuation = annual_revenue * industry_data["avg_revenue_multiple"] if annual_revenue > 0 else 0

        multiples = {
            "revenue_multiple": industry_data["avg_revenue_multiple"],
            "industry_avg_multiple": industry_data["avg_revenue_multiple"],
            "industry_median_multiple": industry_data["median_revenue_multiple"],
            "estimated_valuation": estimated_valuation,

            # Additional ratios
            "revenue_per_employee": annual_revenue / max(metrics.get("employees_count", 1), 1),
            "burn_multiple": metrics.get("burn_rate_monthly", 0) / max(metrics.get("monthly_revenue", 1), 1),
            "ltv_cac_ratio": 3.0,  # Placeholder - would calculate from actual data

            # Growth efficiency
            "growth_efficiency_ratio": metrics.get("growth_rate_percent", 0) / max(metrics.get("burn_rate_monthly", 1), 1)
        }

        return multiples

    async def _gather_market_data(self, analysis: AIAnalysisResult) -> Dict[str, Any]:
        """Gather relevant market data and trends."""
        # In production, this would query external APIs or databases
        market_data = {
            "market_size_billions": self._estimate_market_size(analysis.industry),
            "market_growth_rate": self._get_market_growth_rate(analysis.industry),
            "market_maturity": self._assess_market_maturity(analysis.industry),
            "regulatory_environment": self._assess_regulatory_environment(analysis.industry),
            "funding_trends": {
                "total_funding_last_12m": 15000000000,  # $15B placeholder
                "deal_count_last_12m": 1250,
                "avg_deal_size": 12000000  # $12M
            },
            "exit_trends": {
                "ipo_count_last_24m": 15,
                "acquisition_count_last_24m": 78,
                "avg_exit_multiple": 8.5
            }
        }

        return market_data

    async def _perform_peer_analysis(self, analysis: AIAnalysisResult) -> List[Dict[str, Any]]:
        """Identify and analyze peer companies."""
        # In production, this would query a database of companies
        peers = self._get_industry_peers(analysis.industry, analysis.funding_stage)

        peer_analysis = []
        for peer in peers:
            peer_analysis.append({
                "company_name": peer["name"],
                "funding_stage": peer["stage"],
                "revenue_multiple": peer["multiple"],
                "growth_rate": peer["growth"],
                "similarity_score": peer["similarity"]
            })

        return peer_analysis

    def _calculate_percentile_rankings(self, analysis: AIAnalysisResult, industry_comparison: Dict[str, float]) -> Dict[str, float]:
        """Calculate percentile rankings for key metrics."""
        # Simplified percentile calculation - in production would use actual distribution data
        metrics = analysis.financial_metrics

        rankings = {
            "revenue_percentile": min(90, max(10, 50 + (metrics.get("annual_revenue", 0) / 1000000) * 2)),
            "growth_percentile": min(95, max(5, 50 + (metrics.get("growth_rate_percent", 0) - 100) / 5)),
            "margin_percentile": min(95, max(5, 50 + (metrics.get("gross_margin_percent", 0) - 70) / 2)),
            "team_size_percentile": min(90, max(10, 50 + (metrics.get("employees_count", 0) - 25) / 2))
        }

        return rankings

    def _estimate_market_size(self, industry: IndustryType) -> float:
        """Estimate total addressable market size by industry."""
        market_sizes = {
            IndustryType.AI_ML: 450.0,      # $450B
            IndustryType.FINTECH: 310.0,    # $310B  
            IndustryType.HEALTHTECH: 280.0, # $280B
            IndustryType.SAAS: 220.0,       # $220B
            IndustryType.CLEANTECH: 165.0,  # $165B
            IndustryType.EDTECH: 89.0,      # $89B
            IndustryType.ECOMMERCE: 545.0   # $545B
        }
        return market_sizes.get(industry, 100.0)

    def _get_market_growth_rate(self, industry: IndustryType) -> float:
        """Get market growth rate by industry."""
        growth_rates = {
            IndustryType.AI_ML: 38.5,
            IndustryType.FINTECH: 23.2,
            IndustryType.HEALTHTECH: 15.8,
            IndustryType.SAAS: 18.4,
            IndustryType.CLEANTECH: 28.1,
            IndustryType.EDTECH: 14.7,
            IndustryType.ECOMMERCE: 11.3
        }
        return growth_rates.get(industry, 15.0)

    def _assess_market_maturity(self, industry: IndustryType) -> str:
        """Assess market maturity level."""
        maturity_levels = {
            IndustryType.AI_ML: "Emerging",
            IndustryType.FINTECH: "Growth",
            IndustryType.HEALTHTECH: "Mature",
            IndustryType.SAAS: "Mature",
            IndustryType.CLEANTECH: "Growth",
            IndustryType.EDTECH: "Growth",
            IndustryType.ECOMMERCE: "Mature"
        }
        return maturity_levels.get(industry, "Growth")

    def _assess_regulatory_environment(self, industry: IndustryType) -> str:
        """Assess regulatory environment complexity."""
        regulatory_complexity = {
            IndustryType.AI_ML: "Evolving",
            IndustryType.FINTECH: "Heavy",
            IndustryType.HEALTHTECH: "Heavy", 
            IndustryType.SAAS: "Moderate",
            IndustryType.CLEANTECH: "Moderate",
            IndustryType.EDTECH: "Moderate",
            IndustryType.ECOMMERCE: "Moderate"
        }
        return regulatory_complexity.get(industry, "Moderate")

    def _get_industry_peers(self, industry: IndustryType, stage: FundingStage) -> List[Dict[str, Any]]:
        """Get sample peer companies for comparison."""
        # Sample peer data - in production would query database
        peers_by_industry = {
            IndustryType.AI_ML: [
                {"name": "DataBot AI", "stage": "Series A", "multiple": 16.8, "growth": 225, "similarity": 0.85},
                {"name": "Neural Dynamics", "stage": "Series A", "multiple": 21.2, "growth": 180, "similarity": 0.78},
                {"name": "AI Insights Co", "stage": "Seed", "multiple": 12.5, "growth": 340, "similarity": 0.72}
            ],
            IndustryType.FINTECH: [
                {"name": "PayFlow Tech", "stage": "Series B", "multiple": 13.4, "growth": 190, "similarity": 0.82},
                {"name": "CreditAI", "stage": "Series A", "multiple": 15.7, "growth": 235, "similarity": 0.79},
                {"name": "BlockChain Pay", "stage": "Series A", "multiple": 11.8, "growth": 175, "similarity": 0.75}
            ],
            IndustryType.HEALTHTECH: [
                {"name": "MediCore Systems", "stage": "Series B", "multiple": 8.9, "growth": 145, "similarity": 0.88},
                {"name": "HealthAI Pro", "stage": "Series A", "multiple": 10.2, "growth": 115, "similarity": 0.81},
                {"name": "BioTech Solutions", "stage": "Series A", "multiple": 9.7, "growth": 135, "similarity": 0.76}
            ]
        }

        return peers_by_industry.get(industry, [])
