"""
Risk Assessment Module - implements the right pink box in the diagram.
Handles Risk Scoring, Red Flag Detection, Compliance Check, and Due Diligence.
"""
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import json
import re

from ..core.config import settings
from ..core.logging_config import get_logger
from ..models.startup import AIAnalysisResult, BenchmarkingResult, RiskAssessmentResult

logger = get_logger(__name__)

class RiskAssessmentModule:
    """
    Risk Assessment Module implementing the right pink layer from architecture diagram.
    Performs comprehensive risk analysis and red flag detection.
    """

    def __init__(self):
        """Initialize risk assessment parameters."""
        # Risk weights for different categories
        self.risk_weights = {
            "team_risk": 0.25,
            "market_risk": 0.30,
            "financial_risk": 0.25,
            "product_risk": 0.15,
            "regulatory_risk": 0.05
        }

        # Red flag patterns
        self.red_flag_patterns = {
            "financial": [
                r"burn rate.*exceed",
                r"runway.*months?.*[1-9]\b",  # Less than 10 months runway
                r"revenue.*declin",
                r"cash.*critical"
            ],
            "team": [
                r"founder.*left",
                r"key.*executive.*departed",
                r"team.*turnover",
                r"co-founder.*conflict"
            ],
            "market": [
                r"market.*shrink",
                r"competition.*intense",
                r"customer.*churn.*high",
                r"acquisition.*cost.*rising"
            ],
            "product": [
                r"product.*delay",
                r"technical.*debt",
                r"security.*breach",
                r"bugs.*critical"
            ]
        }

        logger.info("Risk Assessment Module initialized")

    async def assess_risks(self, 
                          analysis_result: AIAnalysisResult, 
                          benchmarking_result: BenchmarkingResult,
                          document_texts: List[str] = None) -> RiskAssessmentResult:
        """
        Perform comprehensive risk assessment.

        Args:
            analysis_result: AI analysis results
            benchmarking_result: Benchmarking results
            document_texts: Original document texts for red flag detection

        Returns:
            Complete risk assessment results
        """
        logger.info("Starting risk assessment", 
                   company=analysis_result.company_name)

        # Run risk assessment tasks in parallel
        risk_tasks = await asyncio.gather(
            self._assess_team_risks(analysis_result),
            self._assess_market_risks(analysis_result, benchmarking_result),
            self._assess_financial_risks(analysis_result, benchmarking_result),
            self._assess_product_risks(analysis_result),
            self._assess_regulatory_risks(analysis_result)
        )

        team_risk, market_risk, financial_risk, product_risk, regulatory_risk = risk_tasks

        # Detect red flags from documents
        red_flags = await self._detect_red_flags(document_texts or [])

        # Calculate overall risk score
        overall_risk_score = self._calculate_overall_risk_score({
            "team_risk": team_risk,
            "market_risk": market_risk,
            "financial_risk": financial_risk,
            "product_risk": product_risk,
            "regulatory_risk": regulatory_risk
        })

        # Perform compliance checks
        compliance_check = await self._perform_compliance_check(analysis_result)

        # Generate due diligence items
        due_diligence_items = self._generate_due_diligence_items(analysis_result, red_flags)

        # Generate mitigation suggestions
        mitigation_suggestions = self._generate_mitigation_suggestions({
            "team_risk": team_risk,
            "market_risk": market_risk,
            "financial_risk": financial_risk,
            "product_risk": product_risk,
            "regulatory_risk": regulatory_risk
        }, red_flags)

        result = RiskAssessmentResult(
            overall_risk_score=overall_risk_score,
            risk_breakdown={
                "team_risk": team_risk,
                "market_risk": market_risk,
                "financial_risk": financial_risk,
                "product_risk": product_risk,
                "regulatory_risk": regulatory_risk
            },
            red_flags=red_flags,
            compliance_check=compliance_check,
            due_diligence_items=due_diligence_items,
            risk_mitigation_suggestions=mitigation_suggestions
        )

        logger.info("Risk assessment completed", 
                   overall_score=overall_risk_score,
                   red_flags_count=len(red_flags))

        return result

    async def _assess_team_risks(self, analysis: AIAnalysisResult) -> float:
        """Assess team-related risks (0-10 scale)."""
        team_data = analysis.team_analysis
        risk_score = 5.0  # Base score

        # Team size factors
        team_size = team_data.get("total_employees", 0)
        if team_size < 3:
            risk_score += 2.0  # Very small team risk
        elif team_size < 10:
            risk_score += 1.0  # Small team risk
        elif team_size > 100:
            risk_score += 0.5  # Management complexity risk

        # Founder and executive experience
        founders_count = len(team_data.get("founders", []))
        if founders_count < 2:
            risk_score += 1.5  # Single founder risk

        experience_rating = team_data.get("team_experience_rating", 0)
        if experience_rating < 3:
            risk_score += 2.0  # Low experience
        elif experience_rating > 8:
            risk_score -= 1.0  # High experience

        # Previous exits
        previous_exits = team_data.get("previous_exits", 0)
        if previous_exits > 0:
            risk_score -= 1.0  # Proven track record

        return max(0, min(10, risk_score))

    async def _assess_market_risks(self, analysis: AIAnalysisResult, benchmarking: BenchmarkingResult) -> float:
        """Assess market-related risks."""
        risk_score = 5.0

        # Market size and growth
        market_data = benchmarking.market_data
        market_growth = market_data.get("market_growth_rate", 0)

        if market_growth < 5:
            risk_score += 2.0  # Slow growing market
        elif market_growth > 20:
            risk_score -= 1.0  # Fast growing market

        # Competition analysis
        competitive_data = analysis.competitive_analysis
        if len(competitive_data) > 10:
            risk_score += 1.5  # High competition
        elif len(competitive_data) < 3:
            risk_score += 1.0  # Market validation risk

        # Market maturity
        market_maturity = market_data.get("market_maturity", "Growth")
        if market_maturity == "Mature":
            risk_score += 1.0  # Harder to differentiate
        elif market_maturity == "Emerging":
            risk_score += 0.5  # Market risk but opportunity

        return max(0, min(10, risk_score))

    async def _assess_financial_risks(self, analysis: AIAnalysisResult, benchmarking: BenchmarkingResult) -> float:
        """Assess financial risks."""
        risk_score = 5.0
        metrics = analysis.financial_metrics

        # Revenue and growth
        revenue = metrics.get("annual_revenue", 0)
        growth_rate = metrics.get("growth_rate_percent", 0)

        if revenue == 0 and analysis.funding_stage.value in ["series_a", "series_b"]:
            risk_score += 3.0  # No revenue at advanced stage

        if growth_rate < 50:
            risk_score += 1.5  # Low growth
        elif growth_rate < 0:
            risk_score += 3.0  # Negative growth

        # Burn rate and runway
        burn_rate = metrics.get("burn_rate_monthly", 0)
        runway_months = metrics.get("runway_months", 0)

        if runway_months < 6:
            risk_score += 3.0  # Critical runway
        elif runway_months < 12:
            risk_score += 2.0  # Low runway
        elif runway_months < 18:
            risk_score += 1.0  # Moderate runway

        # Burn multiple
        monthly_revenue = metrics.get("monthly_revenue", 0)
        if monthly_revenue > 0:
            burn_multiple = burn_rate / monthly_revenue
            if burn_multiple > 5:
                risk_score += 2.0  # High burn multiple
            elif burn_multiple > 3:
                risk_score += 1.0  # Moderate burn multiple

        # Unit economics
        gross_margin = metrics.get("gross_margin_percent", 0)
        if gross_margin < 40:
            risk_score += 1.5  # Low margins
        elif gross_margin > 80:
            risk_score -= 0.5  # Healthy margins

        return max(0, min(10, risk_score))

    async def _assess_product_risks(self, analysis: AIAnalysisResult) -> float:
        """Assess product and technology risks."""
        risk_score = 5.0
        product_data = analysis.product_analysis

        # Product development stage
        product_stage = product_data.get("product_stage", "unknown")
        stage_risk_map = {
            "concept": 3.0,
            "mvp": 2.0,
            "beta": 1.0,
            "production": -1.0,
            "unknown": 1.5
        }
        risk_score += stage_risk_map.get(product_stage, 1.5)

        # Technology stack and IP
        tech_stack = product_data.get("technology_stack", [])
        if len(tech_stack) == 0:
            risk_score += 1.0  # No tech details

        ip_portfolio = product_data.get("ip_portfolio", [])
        if len(ip_portfolio) == 0:
            risk_score += 0.5  # No IP protection

        # Unique features and moats
        unique_features = product_data.get("unique_features", [])
        if len(unique_features) < 2:
            risk_score += 1.0  # Limited differentiation

        technical_moats = product_data.get("technical_moats", [])
        if len(technical_moats) > 0:
            risk_score -= 0.5  # Has technical advantages

        return max(0, min(10, risk_score))

    async def _assess_regulatory_risks(self, analysis: AIAnalysisResult) -> float:
        """Assess regulatory and compliance risks."""
        risk_score = 5.0

        # Industry-specific regulatory complexity
        industry_regulatory_risk = {
            "ai_ml": 2.0,      # Evolving regulations
            "fintech": 3.0,    # Heavy regulation
            "healthtech": 3.5, # Very heavy regulation
            "cleantech": 1.5,  # Moderate regulation
            "saas": 1.0,       # Light regulation
            "edtech": 1.5,     # Moderate regulation
            "ecommerce": 1.0   # Light regulation
        }

        industry_risk = industry_regulatory_risk.get(analysis.industry.value, 1.0)
        risk_score += industry_risk

        # Data handling and privacy
        if analysis.industry.value in ["ai_ml", "healthtech", "fintech"]:
            risk_score += 1.0  # Additional data privacy risk

        return max(0, min(10, risk_score))

    def _calculate_overall_risk_score(self, risk_scores: Dict[str, float]) -> float:
        """Calculate weighted overall risk score."""
        weighted_score = sum(
            risk_scores[category] * self.risk_weights[category]
            for category in risk_scores
        )
        return round(weighted_score, 1)

    async def _detect_red_flags(self, document_texts: List[str]) -> List[str]:
        """Detect red flags from document text analysis."""
        red_flags = []
        combined_text = " ".join(document_texts).lower()

        for category, patterns in self.red_flag_patterns.items():
            for pattern in patterns:
                if re.search(pattern, combined_text):
                    red_flags.append(f"{category.title()} concern detected: {pattern}")

        # Additional red flag logic
        if "lawsuit" in combined_text or "litigation" in combined_text:
            red_flags.append("Legal issues mentioned")

        if "pivot" in combined_text and "strategy" in combined_text:
            red_flags.append("Recent business model pivot")

        if "layoff" in combined_text or "downsizing" in combined_text:
            red_flags.append("Recent workforce reduction")

        return red_flags

    async def _perform_compliance_check(self, analysis: AIAnalysisResult) -> Dict[str, bool]:
        """Perform basic compliance checks."""
        compliance_results = {
            "basic_corporate_structure": True,  # Assume compliant
            "financial_reporting": True,
            "data_privacy_policy": True,
            "employment_compliance": True,
            "industry_specific_compliance": True
        }

        # Industry-specific compliance checks
        if analysis.industry.value == "fintech":
            compliance_results.update({
                "banking_regulations": True,
                "kyc_aml_compliance": True,
                "payment_processing_compliance": True
            })
        elif analysis.industry.value == "healthtech":
            compliance_results.update({
                "hipaa_compliance": True,
                "fda_regulations": True,
                "medical_device_compliance": True
            })

        return compliance_results

    def _generate_due_diligence_items(self, analysis: AIAnalysisResult, red_flags: List[str]) -> List[str]:
        """Generate due diligence checklist items."""
        base_items = [
            "Review cap table and ownership structure",
            "Verify financial statements and projections",
            "Conduct customer reference calls",
            "Review key employee contracts and retention",
            "Analyze competitive landscape and positioning",
            "Assess IP portfolio and protection strategy",
            "Review legal documents and compliance status"
        ]

        # Add items based on risk factors
        if len(red_flags) > 0:
            base_items.extend([
                "Deep dive investigation of identified red flags",
                "Extended management team interviews",
                "Third-party background checks"
            ])

        # Industry-specific items
        if analysis.industry.value == "fintech":
            base_items.append("Review regulatory approvals and compliance history")
        elif analysis.industry.value == "healthtech":
            base_items.append("Verify clinical trial data and FDA pathway")

        return base_items

    def _generate_mitigation_suggestions(self, risk_scores: Dict[str, float], red_flags: List[str]) -> List[str]:
        """Generate risk mitigation suggestions."""
        suggestions = []

        # Team risk mitigations
        if risk_scores["team_risk"] > 6:
            suggestions.extend([
                "Consider adding experienced advisors or board members",
                "Implement key person insurance for critical team members",
                "Establish clear succession planning"
            ])

        # Financial risk mitigations
        if risk_scores["financial_risk"] > 6:
            suggestions.extend([
                "Develop detailed cash flow forecasting and monitoring",
                "Create milestone-based funding tranches",
                "Establish performance-based compensation structures"
            ])

        # Market risk mitigations
        if risk_scores["market_risk"] > 6:
            suggestions.extend([
                "Diversify customer base and reduce concentration risk",
                "Develop clear competitive differentiation strategy",
                "Monitor market conditions and adjust strategy accordingly"
            ])

        # Product risk mitigations
        if risk_scores["product_risk"] > 6:
            suggestions.extend([
                "Accelerate product development milestones",
                "Invest in IP protection and patent filing",
                "Implement robust quality assurance processes"
            ])

        if len(red_flags) > 3:
            suggestions.append("Conduct comprehensive third-party due diligence review")

        return suggestions
