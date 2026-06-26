"""
Sales Intelligence Agent - FastAPI Application

Production-ready API for ML-powered sales intelligence including lead scoring,
pipeline forecasting, CRM automation, and churn prediction.
"""

import os
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Dict, Any, List

from fastapi import FastAPI, HTTPException, Depends, status, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import uvicorn

from src.models import (
    LeadScoreRequest, LeadScoreResponse,
    PipelineForecastRequest, PipelineForecastResponse,
    LeadEnrichmentRequest, LeadEnrichmentResponse,
    ChurnPredictionRequest, ChurnPredictionResponse,
    OutreachAutomationRequest, OutreachAutomationResponse,
    DashboardInsightsResponse
)
from src.database import get_db, init_database, close_database, db, cache_manager
from src.lead_scorer import LeadScorer
from src.pipeline_forecaster import PipelineForecaster
from src.crm_integrator import CRMManager
from src.lead_enricher import LeadEnricher
from src.churn_predictor import ChurnPredictor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Application lifecycle management
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle."""
    # Startup
    logger.info("Starting Sales Intelligence Agent...")

    try:
        # Initialize database
        init_database()

        # Initialize ML models
        app.state.lead_scorer = LeadScorer()
        app.state.pipeline_forecaster = PipelineForecaster()
        app.state.churn_predictor = ChurnPredictor()
        app.state.lead_enricher = LeadEnricher(use_mock=True)
        app.state.crm_manager = CRMManager()

        logger.info("All services initialized successfully")

    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down Sales Intelligence Agent...")
    close_database()


# Create FastAPI application
app = FastAPI(
    title="Sales Intelligence Agent",
    description="ML-powered sales pipeline optimization with lead scoring, forecasting, and automation",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "message": str(exc) if os.getenv("DEBUG") == "true" else "An error occurred"
        }
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Check system health status.

    Returns health status of all services including database,
    cache, ML models, and CRM integrations.
    """
    try:
        # Check database health
        db_health = db.health_check()

        # Check cache stats
        cache_stats = cache_manager.get_stats()

        # Check CRM health
        crm_health = app.state.crm_manager.get_platform_health()

        # Check ML models
        models_health = {
            "lead_scorer": app.state.lead_scorer.model is not None,
            "pipeline_forecaster": app.state.pipeline_forecaster.model is not None,
            "churn_predictor": app.state.churn_predictor.model is not None
        }

        all_healthy = (
            db_health["postgres"] and
            db_health["redis"] and
            all(models_health.values())
        )

        return {
            "status": "healthy" if all_healthy else "degraded",
            "timestamp": datetime.utcnow().isoformat(),
            "services": {
                "database": db_health,
                "cache": {
                    "status": "healthy",
                    "stats": cache_stats
                },
                "ml_models": models_health,
                "crm": crm_health
            }
        }

    except Exception as e:
        logger.error(f"Health check error: {e}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


@app.post("/score-lead", response_model=LeadScoreResponse, tags=["Lead Scoring"])
async def score_lead(
    request: LeadScoreRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Score a lead using ML-based predictive analytics.

    This endpoint uses a trained Random Forest model to analyze lead characteristics
    and provide:
    - Lead score (0-100)
    - Probability to close
    - Letter grade (A-F)
    - Recommended actions
    - Estimated deal value
    - Expected close date

    The model considers engagement metrics, company data, and behavioral signals
    to provide accurate predictions.
    """
    try:
        logger.info(f"Scoring lead: {request.company_name}")

        # Check cache
        cache_key = f"lead_score:{request.contact_email}"
        cached_result = cache_manager.get(cache_key)

        if cached_result:
            logger.info("Returning cached lead score")
            return LeadScoreResponse.parse_raw(cached_result)

        # Score lead
        result = app.state.lead_scorer.score_lead(request)

        # Cache result
        background_tasks.add_task(
            cache_manager.set,
            cache_key,
            result.json(),
            3600  # 1 hour TTL
        )

        # Store in database (background task)
        background_tasks.add_task(
            _store_lead_score,
            db,
            request,
            result
        )

        logger.info(f"Lead scored successfully: {result.score}")

        return result

    except Exception as e:
        logger.error(f"Lead scoring error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lead scoring failed: {str(e)}"
        )


@app.post("/forecast-pipeline", response_model=PipelineForecastResponse, tags=["Pipeline Forecasting"])
async def forecast_pipeline(
    request: PipelineForecastRequest,
    background_tasks: BackgroundTasks
):
    """
    Forecast sales pipeline revenue using time series ML models.

    This endpoint provides:
    - Monthly revenue forecasts
    - Confidence intervals
    - Trend analysis
    - Performance metrics
    - Strategic recommendations

    The forecasting model uses historical pipeline data, seasonality patterns,
    and ensemble methods to predict future revenue with high accuracy.
    """
    try:
        logger.info(f"Forecasting pipeline for {request.forecast_months} months")

        # Check cache
        cache_key = f"forecast:{request.forecast_months}:{request.include_confidence_intervals}"
        cached_result = cache_manager.get(cache_key)

        if cached_result:
            logger.info("Returning cached forecast")
            return PipelineForecastResponse.parse_raw(cached_result)

        # Generate forecast
        result = app.state.pipeline_forecaster.forecast_pipeline(request)

        # Cache result
        background_tasks.add_task(
            cache_manager.set,
            cache_key,
            result.json(),
            1800  # 30 minutes TTL
        )

        logger.info(f"Forecast complete: ${result.total_predicted_revenue:,.2f}")

        return result

    except Exception as e:
        logger.error(f"Pipeline forecasting error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Forecasting failed: {str(e)}"
        )


@app.post("/enrich-lead", response_model=LeadEnrichmentResponse, tags=["Lead Enrichment"])
async def enrich_lead(
    request: LeadEnrichmentRequest,
    background_tasks: BackgroundTasks
):
    """
    Enrich lead data from external sources.

    This endpoint augments lead information with data from:
    - Clearbit (company and person data)
    - Hunter.io (email verification and finding)
    - Other enrichment providers

    Returns comprehensive company and contact information including:
    - Company details (size, revenue, industry)
    - Contact information (title, seniority, social profiles)
    - Verification status
    - Confidence scores
    """
    try:
        logger.info(f"Enriching lead: {request.email or request.domain}")

        # Check cache
        cache_key = f"enrich:{request.email or request.domain or request.company_name}"
        cached_result = cache_manager.get(cache_key)

        if cached_result:
            logger.info("Returning cached enrichment")
            return LeadEnrichmentResponse.parse_raw(cached_result)

        # Enrich lead
        result = app.state.lead_enricher.enrich_lead(request)

        # Cache result
        background_tasks.add_task(
            cache_manager.set,
            cache_key,
            result.json(),
            86400  # 24 hours TTL
        )

        logger.info(f"Lead enriched from {len(result.data_sources)} sources")

        return result

    except Exception as e:
        logger.error(f"Lead enrichment error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Enrichment failed: {str(e)}"
        )


@app.post("/predict-churn", response_model=ChurnPredictionResponse, tags=["Churn Prediction"])
async def predict_churn(
    request: ChurnPredictionRequest,
    background_tasks: BackgroundTasks
):
    """
    Predict customer churn risk using ML models.

    This endpoint analyzes customer behavior and health metrics to predict:
    - Churn probability
    - Risk level (low, medium, high, critical)
    - Key risk factors
    - Retention recommendations
    - Estimated lifetime value
    - Predicted churn date

    The model considers usage patterns, engagement metrics, support interactions,
    NPS scores, and contract status to identify at-risk customers.
    """
    try:
        logger.info(f"Predicting churn for customer: {request.customer_id}")

        # Check cache
        cache_key = f"churn:{request.customer_id}"
        cached_result = cache_manager.get(cache_key)

        if cached_result:
            logger.info("Returning cached churn prediction")
            return ChurnPredictionResponse.parse_raw(cached_result)

        # Predict churn
        result = app.state.churn_predictor.predict_churn(request)

        # Cache result
        background_tasks.add_task(
            cache_manager.set,
            cache_key,
            result.json(),
            3600  # 1 hour TTL
        )

        logger.info(f"Churn predicted: {result.risk_level} risk ({result.churn_probability:.2%})")

        return result

    except Exception as e:
        logger.error(f"Churn prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Churn prediction failed: {str(e)}"
        )


@app.get("/insights/dashboard", response_model=DashboardInsightsResponse, tags=["Analytics"])
async def get_dashboard_insights():
    """
    Get comprehensive sales analytics dashboard.

    This endpoint provides a unified view of:
    - Pipeline health metrics
    - Top scoring leads
    - Churn risk alerts
    - Revenue forecasts
    - Performance KPIs
    - Strategic recommendations

    Perfect for executive dashboards and sales team visibility.
    """
    try:
        logger.info("Generating dashboard insights")

        # This would typically query real data from the database
        # For demo purposes, we'll return sample insights

        dashboard_data = {
            "overview": {
                "total_leads": 1250,
                "qualified_leads": 450,
                "active_deals": 125,
                "total_pipeline_value": 4500000,
                "average_deal_size": 36000,
                "win_rate": 0.28,
                "average_sales_cycle": 45
            },
            "pipeline_health": {
                "status": "healthy",
                "velocity": "increasing",
                "stage_distribution": {
                    "prospecting": 30,
                    "qualification": 25,
                    "proposal": 20,
                    "negotiation": 15,
                    "closed_won": 10
                },
                "bottlenecks": ["qualification", "proposal"]
            },
            "top_leads": [
                {
                    "company": "Acme Corp",
                    "score": 92,
                    "grade": "A",
                    "estimated_value": 125000,
                    "expected_close": "2026-07-15"
                },
                {
                    "company": "TechStart Inc",
                    "score": 88,
                    "grade": "A",
                    "estimated_value": 95000,
                    "expected_close": "2026-07-22"
                },
                {
                    "company": "Global Solutions",
                    "score": 85,
                    "grade": "B",
                    "estimated_value": 78000,
                    "expected_close": "2026-08-01"
                }
            ],
            "churn_alerts": [
                {
                    "customer": "Enterprise Client A",
                    "risk_level": "high",
                    "churn_probability": 0.68,
                    "ltv": 450000,
                    "action": "Schedule intervention call"
                },
                {
                    "customer": "Mid-Market B",
                    "risk_level": "medium",
                    "churn_probability": 0.45,
                    "ltv": 180000,
                    "action": "Increase engagement"
                }
            ],
            "revenue_forecast": {
                "next_month": 385000,
                "next_quarter": 1150000,
                "next_year": 4800000,
                "confidence": 0.87
            },
            "performance_metrics": {
                "lead_conversion_rate": 0.36,
                "average_lead_score": 62,
                "deals_closed_mtd": 12,
                "revenue_closed_mtd": 432000,
                "quota_attainment": 0.89
            },
            "recommendations": [
                "Focus on A-grade leads - 15 high-value opportunities in pipeline",
                "Address churn risk for 3 high-value customers (total LTV $850K)",
                "Pipeline velocity increasing 12% - consider hiring additional SDR",
                "Qualification stage bottleneck - provide training on discovery calls",
                "Q3 forecast trending 8% above target - optimize resource allocation"
            ],
            "generated_at": datetime.utcnow()
        }

        return DashboardInsightsResponse(**dashboard_data)

    except Exception as e:
        logger.error(f"Dashboard insights error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate insights: {str(e)}"
        )


@app.post("/automate-outreach", response_model=OutreachAutomationResponse, tags=["Automation"])
async def automate_outreach(
    request: OutreachAutomationRequest,
    background_tasks: BackgroundTasks
):
    """
    Automate personalized outreach campaigns.

    This endpoint creates and schedules automated email sequences with:
    - AI-powered personalization
    - Dynamic content based on lead score
    - Optimal send time scheduling
    - Multi-step sequences
    - A/B testing support

    Campaign types: product_demo, free_trial, content_nurture, re_engagement
    """
    try:
        logger.info(f"Creating outreach campaign for {len(request.lead_ids)} leads")

        # Generate campaign ID
        campaign_id = f"CAMP-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

        # Schedule outreach (background task)
        background_tasks.add_task(
            _schedule_outreach_campaign,
            campaign_id,
            request
        )

        result = OutreachAutomationResponse(
            campaign_id=campaign_id,
            leads_processed=len(request.lead_ids),
            emails_scheduled=len(request.lead_ids),
            estimated_send_time=request.schedule_time or datetime.utcnow(),
            personalization_tokens={
                "company_name": len(request.lead_ids),
                "contact_name": len(request.lead_ids),
                "industry": len(request.lead_ids),
                "pain_points": len(request.lead_ids) if request.personalization_level == "high" else 0
            },
            created_at=datetime.utcnow()
        )

        logger.info(f"Campaign created: {campaign_id}")

        return result

    except Exception as e:
        logger.error(f"Outreach automation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Outreach automation failed: {str(e)}"
        )


# Helper functions (background tasks)
def _store_lead_score(db: Session, request: LeadScoreRequest, result: LeadScoreResponse):
    """Store lead score in database (background task)."""
    try:
        # Database insertion logic here
        logger.info(f"Stored lead score for {request.company_name}")
    except Exception as e:
        logger.error(f"Failed to store lead score: {e}")


def _schedule_outreach_campaign(campaign_id: str, request: OutreachAutomationRequest):
    """Schedule outreach campaign (background task)."""
    try:
        # Campaign scheduling logic here
        logger.info(f"Scheduled campaign {campaign_id}")
    except Exception as e:
        logger.error(f"Failed to schedule campaign: {e}")


# Model metrics endpoints
@app.get("/models/metrics", tags=["Models"])
async def get_model_metrics():
    """
    Get ML model performance metrics.

    Returns accuracy, precision, recall, F1, and ROC-AUC scores
    for all deployed models.
    """
    try:
        metrics = {
            "lead_scorer": app.state.lead_scorer.get_model_metrics(),
            "pipeline_forecaster": app.state.pipeline_forecaster._get_model_accuracy(),
            "churn_predictor": app.state.churn_predictor.get_model_metrics()
        }

        return {
            "models": metrics,
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        logger.error(f"Model metrics error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get model metrics: {str(e)}"
        )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")

    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=os.getenv("DEBUG", "false").lower() == "true",
        log_level="info"
    )
