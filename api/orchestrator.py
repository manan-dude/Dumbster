"""
Main Evaluation Orchestrator - coordinates the entire startup evaluation flow.
Implements the complete data flow from the architecture diagram.
"""
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
import uuid
import tempfile
import os

from ..core.config import settings
from ..core.logging_config import get_logger
from ..models.startup import (
    DocumentInput, DocumentType, StartupEvaluation,
    ProcessedDocument, AIAnalysisResult, BenchmarkingResult, RiskAssessmentResult,
    InvestmentRecommendation
)
from .api.data_processing import DataProcessingLayer
from .api.ai_analysis import AIAnalysisEngine
from .api.benchmarking import BenchmarkingModule
from .risk_assessment import RiskAssessmentModule
from .storage_security import StorageSecurityLayer
from .api.output_layer import OutputLayer

logger = get_logger(__name__)

class EvaluationOrchestrator:
    """
    Main orchestrator implementing the complete startup evaluation flow
    from the architecture diagram.
    """

    def __init__(self):
        """Initialize all service components."""
        self.data_processing = DataProcessingLayer()
        self.ai_analysis = AIAnalysisEngine()
        self.benchmarking = BenchmarkingModule()
        self.risk_assessment = RiskAssessmentModule()
        self.storage_security = StorageSecurityLayer()
        self.output_layer = OutputLayer()

        self.initialized = False
        logger.info("Evaluation Orchestrator created")

    async def initialize(self):
        """Initialize all services."""
        if not self.initialized:
            logger.info("Initializing Evaluation Orchestrator services")
            # Any additional initialization logic can go here
            self.initialized = True
            logger.info("Evaluation Orchestrator fully initialized")

    async def evaluate_startup_from_files(self, 
                                        uploaded_files: List[Dict[str, Any]], 
                                        company_name: Optional[str] = None) -> StartupEvaluation:
        """
        Complete end-to-end startup evaluation from uploaded files.

        This method implements the exact flow shown in the architecture diagram:
        1. Input Layer: Process uploaded files
        2. Data Processing Layer: Extract and process data
        3. AI Analysis Engine: Perform AI analysis
        4. Benchmarking Module & Risk Assessment: Parallel analysis
        5. Storage & Security Layer: Store results
        6. Output Layer: Generate reports

        Args:
            uploaded_files: List of uploaded files with metadata
            company_name: Optional company name override

        Returns:
            Complete startup evaluation with all analysis results
        """
        evaluation_id = str(uuid.uuid4())
        start_time = datetime.now()

        logger.info("Starting complete startup evaluation", 
                   evaluation_id=evaluation_id,
                   files_count=len(uploaded_files),
                   company_name=company_name)

        try:
            # STEP 1: INPUT LAYER - Process uploaded files into DocumentInput format
            logger.info("Step 1: Processing input documents")
            document_inputs = []

            for file_info in uploaded_files:
                doc_input = DocumentInput(
                    document_type=self._detect_document_type(file_info["filename"]),
                    file_path=file_info["file_path"],
                    file_name=file_info["filename"],
                    file_size_bytes=file_info.get("size", 0),
                    mime_type=file_info.get("mime_type", "application/octet-stream")
                )
                document_inputs.append(doc_input)

            # STEP 2: DATA PROCESSING LAYER (Green box in diagram)
            logger.info("Step 2: Data Processing Layer - Cloud Vision, Document AI, Gemini")
            processed_documents = await self.data_processing.process_documents(document_inputs)

            if not processed_documents:
                raise ValueError("No documents were successfully processed")

            # STEP 3: AI ANALYSIS ENGINE (Yellow box in diagram)
            logger.info("Step 3: AI Analysis Engine - Gemini Models, Vertex AI, NLP")
            ai_analysis_result = await self.ai_analysis.analyze_startup(processed_documents)

            # Override company name if provided
            if company_name:
                ai_analysis_result.company_name = company_name

            # STEP 4: PARALLEL ANALYSIS - Benchmarking + Risk Assessment (Pink boxes)
            logger.info("Step 4: Parallel Analysis - Benchmarking & Risk Assessment")

            # Extract document texts for red flag detection
            document_texts = [doc.extracted_text for doc in processed_documents]

            parallel_tasks = await asyncio.gather(
                self.benchmarking.benchmark_startup(ai_analysis_result),
                self.risk_assessment.assess_risks(ai_analysis_result, None, document_texts),
            )

            benchmarking_result, risk_assessment_result = parallel_tasks

            # Update risk assessment with benchmarking data
            risk_assessment_result = await self.risk_assessment.assess_risks(
                ai_analysis_result, benchmarking_result, document_texts
            )

            # STEP 5: GENERATE INVESTMENT RECOMMENDATION
            logger.info("Step 5: Generating investment recommendation")
            investment_recommendation = await self._generate_investment_recommendation(
                ai_analysis_result, benchmarking_result, risk_assessment_result
            )

            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()

            # STEP 6: CREATE COMPLETE EVALUATION OBJECT
            startup_evaluation = StartupEvaluation(
                evaluation_id=evaluation_id,
                company_data=ai_analysis_result,
                benchmarking=benchmarking_result,
                risk_assessment=risk_assessment_result,
                recommendation=investment_recommendation,
                processing_time_seconds=processing_time,
                model_versions={
                    "gemini": "gemini-2.5-pro",
                    "document_ai": "form-parser-v1",
                    "vertex_ai": "vertex-ai-v1",
                    "evaluation_engine": "v1.0.0"
                }
            )

            # STEP 7: STORAGE & SECURITY LAYER (Purple box in diagram)
            logger.info("Step 7: Storage & Security Layer - BigQuery, Firebase, Cloud Storage")
            storage_id = await self.storage_security.store_evaluation_result(startup_evaluation)

            # STEP 8: OUTPUT LAYER (Orange box in diagram) - Generate reports
            logger.info("Step 8: Output Layer - Investment Reports, Deal Notes, Risk Assessments")
            reports = await self.output_layer.generate_all_reports(startup_evaluation)

            # Add reports to the evaluation object
            startup_evaluation.generated_reports = reports

            logger.info("Complete startup evaluation finished successfully",
                       evaluation_id=evaluation_id,
                       company=ai_analysis_result.company_name,
                       recommendation=investment_recommendation.recommendation,
                       confidence=investment_recommendation.confidence_score,
                       processing_time=processing_time)

            return startup_evaluation

        except Exception as e:
            logger.error("Startup evaluation failed", 
                        evaluation_id=evaluation_id,
                        error=str(e))
            raise

        finally:
            # Cleanup temporary files
            for file_info in uploaded_files:
                try:
                    if os.path.exists(file_info["file_path"]):
                        os.unlink(file_info["file_path"])
                except OSError:
                    pass

    def _detect_document_type(self, filename: str) -> DocumentType:
        """Detect document type from filename."""
        filename_lower = filename.lower()

        if any(term in filename_lower for term in ["pitch", "deck", "presentation"]):
            return DocumentType.PITCH_DECK
        elif any(term in filename_lower for term in ["transcript", "call", "meeting"]):
            return DocumentType.CALL_TRANSCRIPT
        elif any(term in filename_lower for term in ["email", "correspondence", "message"]):
            return DocumentType.EMAIL
        elif any(term in filename_lower for term in ["update", "progress", "founder"]):
            return DocumentType.FOUNDER_UPDATE
        else:
            return DocumentType.PUBLIC_DATA

    async def _generate_investment_recommendation(self,
                                               ai_analysis: AIAnalysisResult,
                                               benchmarking: BenchmarkingResult,
                                               risk_assessment: RiskAssessmentResult) -> InvestmentRecommendation:
        """Generate final investment recommendation based on all analyses."""

        # Calculate composite score (weighted average)
        weights = {
            "market_opportunity": 0.25,
            "financial_health": 0.25, 
            "team_quality": 0.20,
            "product_strength": 0.15,
            "risk_factors": 0.15
        }

        # Score individual components (0-10 scale)
        market_score = self._score_market_opportunity(ai_analysis, benchmarking)
        financial_score = self._score_financial_health(ai_analysis, benchmarking)
        team_score = self._score_team_quality(ai_analysis)
        product_score = self._score_product_strength(ai_analysis)
        risk_score = 10 - risk_assessment.overall_risk_score  # Invert risk (lower risk = higher score)

        composite_score = (
            market_score * weights["market_opportunity"] +
            financial_score * weights["financial_health"] +
            team_score * weights["team_quality"] +
            product_score * weights["product_strength"] +
            risk_score * weights["risk_factors"]
        )

        # Generate recommendation based on composite score and risk factors
        recommendation, confidence = self._determine_recommendation(composite_score, risk_assessment)

        # Generate investment thesis
        investment_thesis = self._generate_investment_thesis(ai_analysis, benchmarking, composite_score)

        # Extract key strengths and concerns
        key_strengths = self._extract_key_strengths(ai_analysis, benchmarking)
        key_concerns = self._extract_key_concerns(risk_assessment, benchmarking)

        # Generate next steps
        next_steps = self._generate_next_steps(recommendation, risk_assessment)

        # Generate deal notes
        deal_notes = f"""
        Investment analysis for {ai_analysis.company_name}, a {ai_analysis.industry.value} company 
        in {ai_analysis.funding_stage.value} stage. Composite score: {composite_score:.1f}/10. 
        Key opportunity: {market_score:.1f}/10 market potential. 
        Key risk: {risk_assessment.overall_risk_score:.1f}/10 overall risk.
        Recommendation: {recommendation} with {confidence}% confidence.
        """

        return InvestmentRecommendation(
            recommendation=recommendation,
            confidence_score=confidence,
            composite_score=round(composite_score, 1),
            investment_thesis=investment_thesis,
            key_strengths=key_strengths,
            key_concerns=key_concerns,
            next_steps=next_steps,
            deal_notes=deal_notes.strip()
        )

    def _score_market_opportunity(self, ai_analysis: AIAnalysisResult, benchmarking: BenchmarkingResult) -> float:
        """Score market opportunity (0-10)."""
        base_score = 5.0

        # Market growth rate
        market_growth = benchmarking.market_data.get("market_growth_rate", 15)
        if market_growth > 25:
            base_score += 2.0
        elif market_growth > 15:
            base_score += 1.0
        elif market_growth < 5:
            base_score -= 1.0

        # Market size
        market_size = benchmarking.market_data.get("market_size_billions", 100)
        if market_size > 200:
            base_score += 1.0
        elif market_size < 50:
            base_score -= 0.5

        return max(0, min(10, base_score))

    def _score_financial_health(self, ai_analysis: AIAnalysisResult, benchmarking: BenchmarkingResult) -> float:
        """Score financial health (0-10)."""
        base_score = 5.0
        metrics = ai_analysis.financial_metrics

        # Growth rate
        growth_rate = metrics.get("growth_rate_percent", 0)
        if growth_rate > 200:
            base_score += 2.0
        elif growth_rate > 100:
            base_score += 1.5
        elif growth_rate > 50:
            base_score += 1.0
        elif growth_rate < 0:
            base_score -= 2.0

        # Revenue
        revenue = metrics.get("annual_revenue", 0)
        if revenue > 5000000:  # $5M+
            base_score += 1.0
        elif revenue > 1000000:  # $1M+
            base_score += 0.5

        # Margins
        gross_margin = metrics.get("gross_margin_percent", 0)
        if gross_margin > 75:
            base_score += 1.0
        elif gross_margin < 40:
            base_score -= 1.0

        return max(0, min(10, base_score))

    def _score_team_quality(self, ai_analysis: AIAnalysisResult) -> float:
        """Score team quality (0-10)."""
        base_score = 5.0
        team_data = ai_analysis.team_analysis

        # Experience rating
        experience_rating = team_data.get("team_experience_rating", 5)
        base_score += (experience_rating - 5) * 0.5

        # Previous exits
        if team_data.get("previous_exits", 0) > 0:
            base_score += 1.5

        # Team size appropriateness
        team_size = team_data.get("total_employees", 0)
        if 5 <= team_size <= 50:  # Good size range
            base_score += 0.5

        return max(0, min(10, base_score))

    def _score_product_strength(self, ai_analysis: AIAnalysisResult) -> float:
        """Score product strength (0-10)."""
        base_score = 5.0
        product_data = ai_analysis.product_analysis

        # Product stage
        product_stage = product_data.get("product_stage", "unknown")
        if product_stage == "production":
            base_score += 2.0
        elif product_stage == "beta":
            base_score += 1.0
        elif product_stage == "mvp":
            base_score += 0.5
        elif product_stage == "concept":
            base_score -= 1.0

        # Unique features
        unique_features = len(product_data.get("unique_features", []))
        base_score += min(2.0, unique_features * 0.5)

        # IP portfolio
        ip_count = len(product_data.get("ip_portfolio", []))
        base_score += min(1.0, ip_count * 0.25)

        return max(0, min(10, base_score))

    def _determine_recommendation(self, composite_score: float, risk_assessment: RiskAssessmentResult) -> tuple:
        """Determine investment recommendation and confidence."""
        red_flags_count = len(risk_assessment.red_flags)
        overall_risk = risk_assessment.overall_risk_score

        # Base recommendation on composite score
        if composite_score >= 8.0 and overall_risk <= 4.0 and red_flags_count == 0:
            return "STRONG_BUY", 85
        elif composite_score >= 7.0 and overall_risk <= 5.0 and red_flags_count <= 1:
            return "BUY", 75
        elif composite_score >= 6.0 and overall_risk <= 6.0 and red_flags_count <= 2:
            return "CAUTIOUS_OPTIMISM", 65
        elif composite_score >= 4.5 and overall_risk <= 7.0:
            return "HOLD", 55
        else:
            return "PASS", 70

    def _generate_investment_thesis(self, ai_analysis: AIAnalysisResult, benchmarking: BenchmarkingResult, score: float) -> str:
        """Generate investment thesis narrative."""
        company = ai_analysis.company_name
        industry = ai_analysis.industry.value.replace("_", " ").title()

        market_size = benchmarking.market_data.get("market_size_billions", 100)
        growth_rate = ai_analysis.financial_metrics.get("growth_rate_percent", 0)

        thesis = f"""{company} is a {industry} company operating in a ${market_size:.0f}B market. 
        The company demonstrates {growth_rate:.0f}% growth and shows {"strong" if score >= 7 else "moderate" if score >= 5 else "limited"} 
        potential for venture scale returns. Key factors include market opportunity, 
        {"experienced" if ai_analysis.team_analysis.get("team_experience_rating", 0) > 6 else "developing"} team, 
        and {"advanced" if ai_analysis.product_analysis.get("product_stage") == "production" else "early-stage"} product development."""

        return thesis.strip()

    def _extract_key_strengths(self, ai_analysis: AIAnalysisResult, benchmarking: BenchmarkingResult) -> List[str]:
        """Extract key investment strengths."""
        strengths = []

        # Market strengths
        market_growth = benchmarking.market_data.get("market_growth_rate", 0)
        if market_growth > 20:
            strengths.append(f"High-growth market ({market_growth:.0f}% CAGR)")

        # Financial strengths
        growth_rate = ai_analysis.financial_metrics.get("growth_rate_percent", 0)
        if growth_rate > 100:
            strengths.append(f"Strong revenue growth ({growth_rate:.0f}%)")

        margin = ai_analysis.financial_metrics.get("gross_margin_percent", 0)
        if margin > 70:
            strengths.append(f"Healthy gross margins ({margin:.0f}%)")

        # Team strengths
        if ai_analysis.team_analysis.get("previous_exits", 0) > 0:
            strengths.append("Experienced team with previous exits")

        # Product strengths
        if ai_analysis.product_analysis.get("product_stage") == "production":
            strengths.append("Production-ready product with market traction")

        # Add generic strengths if list is short
        if len(strengths) < 3:
            strengths.extend([
                "Clear market opportunity identified",
                "Solid business fundamentals",
                "Experienced management team"
            ])

        return strengths[:5]  # Limit to top 5

    def _extract_key_concerns(self, risk_assessment: RiskAssessmentResult, benchmarking: BenchmarkingResult) -> List[str]:
        """Extract key investment concerns."""
        concerns = []

        # Use red flags as primary concerns
        concerns.extend(risk_assessment.red_flags[:3])

        # Add risk-based concerns
        if risk_assessment.overall_risk_score > 7:
            concerns.append("High overall risk profile requires mitigation")

        # Add generic concerns if list is short
        if len(concerns) < 3:
            concerns.extend([
                "Market competition and differentiation challenges",
                "Execution risk in scaling operations",
                "Capital requirements for growth"
            ])

        return concerns[:5]  # Limit to top 5

    def _generate_next_steps(self, recommendation: str, risk_assessment: RiskAssessmentResult) -> List[str]:
        """Generate next steps based on recommendation."""
        if recommendation in ["STRONG_BUY", "BUY"]:
            return [
                "Schedule management team deep dive sessions",
                "Conduct customer reference calls and market validation",
                "Review detailed financial projections and unit economics",
                "Negotiate term sheet and investment structure",
                "Complete legal and technical due diligence"
            ]
        elif recommendation == "CAUTIOUS_OPTIMISM":
            return [
                "Address identified red flags and risk concerns",
                "Extended due diligence on key risk factors",
                "Consider smaller initial investment with milestones",
                "Validate market assumptions and competitive position"
            ]
        elif recommendation == "HOLD":
            return [
                "Monitor company progress over next 6-12 months",
                "Reassess when key milestones are achieved",
                "Maintain relationship for future opportunities"
            ]
        else:  # PASS
            return [
                "Politely decline investment opportunity",
                "Provide constructive feedback to founders",
                "Keep company in pipeline for future stages"
            ]

    async def cleanup(self):
        """Cleanup resources on shutdown."""
        logger.info("Cleaning up Evaluation Orchestrator resources")
        # Add any cleanup logic here
