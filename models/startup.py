"""
Data models for startup information following the platform architecture.
"""
from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator
from enum import Enum

class DocumentType(str, Enum):
    """Document types as shown in the input layer."""
    PITCH_DECK = "pitch_deck"
    CALL_TRANSCRIPT = "call_transcript"
    EMAIL = "email"
    FOUNDER_UPDATE = "founder_update"
    PUBLIC_DATA = "public_data"

class FundingStage(str, Enum):
    """Funding stages for startup categorization."""
    PRE_SEED = "pre_seed"
    SEED = "seed"
    SERIES_A = "series_a"
    SERIES_B = "series_b"
    SERIES_C = "series_c"
    GROWTH = "growth"

class IndustryType(str, Enum):
    """Industry types for benchmarking."""
    AI_ML = "ai_ml"
    FINTECH = "fintech"
    HEALTHTECH = "healthtech"
    CLEANTECH = "cleantech"
    EDTECH = "edtech"
    SAAS = "saas"
    ECOMMERCE = "ecommerce"

class DocumentInput(BaseModel):
    """Input document model - top layer of diagram."""
    document_type: DocumentType
    file_path: str
    file_name: str
    upload_timestamp: datetime = Field(default_factory=datetime.now)
    file_size_bytes: int
    mime_type: str

class ProcessedDocument(BaseModel):
    """Processed document from Data Processing Layer."""
    document_id: str
    document_type: DocumentType
    extracted_text: str
    structured_data: Dict[str, Any] = Field(default_factory=dict)
    entities_extracted: Dict[str, Any] = Field(default_factory=dict)
    processing_metadata: Dict[str, Any] = Field(default_factory=dict)
    confidence_score: float = Field(ge=0, le=1)
    processing_timestamp: datetime = Field(default_factory=datetime.now)

class AIAnalysisResult(BaseModel):
    """Result from AI Analysis Engine."""
    company_name: str
    industry: IndustryType
    funding_stage: FundingStage
    business_description: str
    market_opportunity: Dict[str, Any] = Field(default_factory=dict)
    financial_metrics: Dict[str, float] = Field(default_factory=dict)
    team_analysis: Dict[str, Any] = Field(default_factory=dict)
    product_analysis: Dict[str, Any] = Field(default_factory=dict)
    competitive_analysis: List[str] = Field(default_factory=list)
    key_insights: List[str] = Field(default_factory=list)
    confidence_score: float = Field(ge=0, le=1)
    analysis_timestamp: datetime = Field(default_factory=datetime.now)

class BenchmarkingResult(BaseModel):
    """Result from Benchmarking Module."""
    industry_comparison: Dict[str, float] = Field(default_factory=dict)
    financial_multiples: Dict[str, float] = Field(default_factory=dict)
    market_data: Dict[str, Any] = Field(default_factory=dict)
    peer_analysis: List[Dict[str, Any]] = Field(default_factory=list)
    percentile_rankings: Dict[str, float] = Field(default_factory=dict)
    benchmark_timestamp: datetime = Field(default_factory=datetime.now)

class RiskAssessmentResult(BaseModel):
    """Result from Risk Assessment Module."""
    overall_risk_score: float = Field(ge=0, le=10)
    risk_breakdown: Dict[str, float] = Field(default_factory=dict)
    red_flags: List[str] = Field(default_factory=list)
    compliance_check: Dict[str, bool] = Field(default_factory=dict)
    due_diligence_items: List[str] = Field(default_factory=list)
    risk_mitigation_suggestions: List[str] = Field(default_factory=list)
    assessment_timestamp: datetime = Field(default_factory=datetime.now)

class InvestmentRecommendation(BaseModel):
    """Final output from Output Layer."""
    recommendation: str  # STRONG_BUY, BUY, CAUTIOUS_OPTIMISM, HOLD, PASS
    confidence_score: int = Field(ge=0, le=100)
    composite_score: float = Field(ge=0, le=10)
    investment_thesis: str
    key_strengths: List[str] = Field(default_factory=list)
    key_concerns: List[str] = Field(default_factory=list)
    next_steps: List[str] = Field(default_factory=list)
    deal_notes: str
    recommendation_timestamp: datetime = Field(default_factory=datetime.now)

class StartupEvaluation(BaseModel):
    """Complete evaluation result - final output."""
    evaluation_id: str
    company_data: AIAnalysisResult
    benchmarking: BenchmarkingResult
    risk_assessment: RiskAssessmentResult
    recommendation: InvestmentRecommendation
    processing_time_seconds: float
    evaluation_timestamp: datetime = Field(default_factory=datetime.now)
    model_versions: Dict[str, str] = Field(default_factory=dict)
