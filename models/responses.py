"""
Response models for API endpoints.
"""
from typing import Dict, List, Any, Optional
from pydantic import BaseModel

class BaseResponse(BaseModel):
    """Base response model."""
    success: bool
    message: Optional[str] = None

class EvaluationResponse(BaseResponse):
    """Response for startup evaluation."""
    evaluation_id: str
    data: Optional[Dict[str, Any]] = None

class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    services: Dict[str, str]

class BenchmarkResponse(BaseResponse):
    """Industry benchmark response."""
    industry: str
    data: Dict[str, Any]

class EvaluationListResponse(BaseResponse):
    """List of evaluations response."""
    count: int
    data: List[Dict[str, Any]]

class AnalyticsResponse(BaseResponse):
    """Analytics data response."""
    industry: str
    period_days: int
    data: Dict[str, Any]
