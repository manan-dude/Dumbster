"""
Main FastAPI application implementing the AI-powered startup evaluation platform.
"""
from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from typing import List, Dict, Any, Optional
import tempfile
import os
from pathlib import Path

from src.core.config import settings
from src.core.logging_config import setup_logging
from src.services.evaluation_orchestrator import EvaluationOrchestrator
from src.api.routes import router
from src.models.responses import EvaluationResponse, HealthResponse

# Setup logging
setup_logging()

# Create FastAPI app
app = FastAPI(
    title="AI-Powered Startup Evaluation Platform",
    description="Automated startup due diligence using Google AI technologies",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1")

# Mount static files for frontend
if Path("frontend/build").exists():
    app.mount("/static", StaticFiles(directory="frontend/build/static"), name="static")

# Global orchestrator instance
orchestrator: Optional[EvaluationOrchestrator] = None

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    global orchestrator
    orchestrator = EvaluationOrchestrator()
    await orchestrator.initialize()

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    if orchestrator:
        await orchestrator.cleanup()

@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        services={
            "database": "connected",
            "ai_services": "ready",
            "storage": "available"
        }
    )

@app.get("/")
async def root():
    """Serve the main application page."""
    if Path("frontend/build/index.html").exists():
        with open("frontend/build/index.html", "r") as f:
            return f.read()
    return {"message": "AI-Powered Startup Evaluation Platform API", "docs": "/api/docs"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        access_log=True
    )
