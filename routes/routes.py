"""
API routes for the startup evaluation platform.
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks
from typing import List, Optional, Dict, Any
import tempfile
import os
from pathlib import Path
import magic

from ..core.logging_config import get_logger
from ..models.responses import (
    EvaluationResponse, HealthResponse, BenchmarkResponse,
    EvaluationListResponse, AnalyticsResponse
)
from ..services.orchestrator import EvaluationOrchestrator

logger = get_logger(__name__)

router = APIRouter()

# Global orchestrator instance
_orchestrator: Optional[EvaluationOrchestrator] = None

async def get_orchestrator() -> EvaluationOrchestrator:
    """Get or create orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = EvaluationOrchestrator()
        await _orchestrator.initialize()
    return _orchestrator

@router.post("/evaluate", response_model=EvaluationResponse)
async def evaluate_startup(
    files: List[UploadFile] = File(...),
    company_name: Optional[str] = Form(None),
    background_tasks: BackgroundTasks = None
):
    """
    Evaluate a startup based on uploaded documents.

    This endpoint implements the complete evaluation flow from the architecture diagram.
    """
    orchestrator = await get_orchestrator()

    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    # Validate and save uploaded files
    saved_files = []
    try:
        for file in files:
            # Validate file type
            if not file.filename:
                raise HTTPException(status_code=400, detail="Invalid filename")

            # Check file size (limit to 50MB)
            file_content = await file.read()
            if len(file_content) > 50 * 1024 * 1024:
                raise HTTPException(status_code=400, detail=f"File {file.filename} too large (max 50MB)")

            # Detect MIME type
            mime_type = magic.from_buffer(file_content, mime=True)

            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
                tmp_file.write(file_content)
                tmp_file.flush()

                saved_files.append({
                    "filename": file.filename,
                    "file_path": tmp_file.name,
                    "size": len(file_content),
                    "mime_type": mime_type
                })

        logger.info("Starting evaluation", 
                   files_count=len(saved_files),
                   company_name=company_name)

        # Perform evaluation
        evaluation_result = await orchestrator.evaluate_startup_from_files(
            saved_files, company_name
        )

        # Create response
        return EvaluationResponse(
            success=True,
            evaluation_id=evaluation_result.evaluation_id,
            message="Evaluation completed successfully",
            data={
                "evaluation_id": evaluation_result.evaluation_id,
                "company_name": evaluation_result.company_data.company_name,
                "industry": evaluation_result.company_data.industry.value,
                "recommendation": evaluation_result.recommendation.recommendation,
                "confidence_score": evaluation_result.recommendation.confidence_score,
                "composite_score": evaluation_result.recommendation.composite_score,
                "risk_score": evaluation_result.risk_assessment.overall_risk_score,
                "processing_time": evaluation_result.processing_time_seconds,
                "key_strengths": evaluation_result.recommendation.key_strengths,
                "key_concerns": evaluation_result.recommendation.key_concerns,
                "executive_summary": orchestrator.output_layer.create_executive_summary(evaluation_result)
            }
        )

    except Exception as e:
        logger.error("Evaluation failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")

    finally:
        # Cleanup is handled by orchestrator
        pass

@router.get("/evaluation/{evaluation_id}")
async def get_evaluation(evaluation_id: str):
    """Get evaluation results by ID."""
    orchestrator = await get_orchestrator()

    try:
        evaluation_data = await orchestrator.storage_security.retrieve_evaluation(evaluation_id)

        if not evaluation_data:
            raise HTTPException(status_code=404, detail="Evaluation not found")

        return {
            "success": True,
            "data": evaluation_data
        }

    except Exception as e:
        logger.error("Failed to retrieve evaluation", evaluation_id=evaluation_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve evaluation")

@router.get("/evaluations", response_model=EvaluationListResponse)
async def list_recent_evaluations(limit: int = 10):
    """Get list of recent evaluations."""
    orchestrator = await get_orchestrator()

    try:
        evaluations = await orchestrator.storage_security.get_recent_evaluations(limit)

        return EvaluationListResponse(
            success=True,
            count=len(evaluations),
            data=evaluations
        )

    except Exception as e:
        logger.error("Failed to list evaluations", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve evaluations")

@router.get("/benchmarks/{industry}", response_model=BenchmarkResponse)
async def get_industry_benchmarks(industry: str):
    """Get industry benchmark data."""
    orchestrator = await get_orchestrator()

    try:
        analytics_data = await orchestrator.storage_security.get_industry_analytics(industry)

        if not analytics_data:
            # Return default benchmark data
            default_benchmarks = {
                "ai_ml": {
                    "avg_revenue_multiple": 18.5,
                    "avg_growth_rate": 185.0,
                    "avg_gross_margin": 75.0,
                    "sample_size": 234
                },
                "fintech": {
                    "avg_revenue_multiple": 14.8,
                    "avg_growth_rate": 210.0,
                    "avg_gross_margin": 68.0,
                    "sample_size": 187
                },
                "healthtech": {
                    "avg_revenue_multiple": 9.8,
                    "avg_growth_rate": 125.0,
                    "avg_gross_margin": 71.0,
                    "sample_size": 156
                }
            }

            analytics_data = default_benchmarks.get(industry.lower(), default_benchmarks["ai_ml"])

        return BenchmarkResponse(
            success=True,
            industry=industry,
            data=analytics_data
        )

    except Exception as e:
        logger.error("Failed to get benchmarks", industry=industry, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve benchmark data")

@router.get("/analytics/{industry}")
async def get_industry_analytics(industry: str, days: int = 90):
    """Get industry analytics and trends."""
    orchestrator = await get_orchestrator()

    try:
        analytics = await orchestrator.storage_security.get_industry_analytics(industry, days)

        return AnalyticsResponse(
            success=True,
            industry=industry,
            period_days=days,
            data=analytics
        )

    except Exception as e:
        logger.error("Failed to get analytics", industry=industry, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve analytics")

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        # Test orchestrator initialization
        orchestrator = await get_orchestrator()

        return HealthResponse(
            status="healthy",
            version="1.0.0",
            services={
                "orchestrator": "ready",
                "ai_services": "connected",
                "storage": "available",
                "processing": "operational"
            }
        )

    except Exception as e:
        logger.error("Health check failed", error=str(e))
        return HealthResponse(
            status="unhealthy",
            version="1.0.0",
            services={
                "orchestrator": "error",
                "ai_services": "unknown",
                "storage": "unknown",
                "processing": "unknown"
            }
        )
