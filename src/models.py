"""
Pydantic models and database schemas for Sales Intelligence Agent.

This module defines all data models, request/response schemas, and database models
used throughout the application.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, EmailStr, validator, constr, confloat
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


# Enums
class LeadStatus(str, Enum):
    """Lead status enumeration."""
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    UNQUALIFIED = "unqualified"
    CONVERTED = "converted"
    LOST = "lost"


class DealStage(str, Enum):
    """Deal stage enumeration."""
    PROSPECTING = "prospecting"
    QUALIFICATION = "qualification"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class IndustryType(str, Enum):
    """Industry type enumeration."""
    TECHNOLOGY = "technology"
    HEALTHCARE = "healthcare"
    FINANCE = "finance"
    RETAIL = "retail"
    MANUFACTURING = "manufacturing"
    EDUCATION = "education"
    REAL_ESTATE = "real_estate"
    OTHER = "other"


class ChurnRisk(str, Enum):
    """Churn risk level enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# Request Models
class LeadScoreRequest(BaseModel):
    """Request model for lead scoring."""
    lead_id: Optional[str] = Field(None, description="Optional lead ID for tracking")
    company_name: str = Field(..., min_length=1, max_length=255, description="Company name")
    industry: IndustryType = Field(..., description="Industry type")
    company_size: int = Field(..., ge=1, description="Number of employees")
    annual_revenue: float = Field(..., ge=0, description="Annual revenue in USD")
    website_visits: int = Field(0, ge=0, description="Number of website visits")
    email_opens: int = Field(0, ge=0, description="Number of email opens")
    email_clicks: int = Field(0, ge=0, description="Number of email clicks")
    content_downloads: int = Field(0, ge=0, description="Number of content downloads")
    demo_requested: bool = Field(False, description="Whether demo was requested")
    contact_name: str = Field(..., min_length=1, max_length=255, description="Contact person name")
    contact_email: EmailStr = Field(..., description="Contact email address")
    contact_title: str = Field(..., min_length=1, max_length=255, description="Contact job title")
    lead_source: str = Field(..., min_length=1, max_length=100, description="Lead source")
    days_since_first_contact: int = Field(0, ge=0, description="Days since first contact")

    class Config:
        json_schema_extra = {
            "example": {
                "company_name": "Acme Corporation",
                "industry": "technology",
                "company_size": 500,
                "annual_revenue": 10000000.0,
                "website_visits": 15,
                "email_opens": 8,
                "email_clicks": 3,
                "content_downloads": 2,
                "demo_requested": True,
                "contact_name": "John Doe",
                "contact_email": "john.doe@acme.com",
                "contact_title": "VP of Engineering",
                "lead_source": "webinar",
                "days_since_first_contact": 7
            }
        }


class LeadScoreResponse(BaseModel):
    """Response model for lead scoring."""
    lead_id: Optional[str] = None
    score: confloat(ge=0.0, le=100.0) = Field(..., description="Lead score (0-100)")
    probability_to_close: confloat(ge=0.0, le=1.0) = Field(..., description="Probability to close (0-1)")
    grade: str = Field(..., description="Lead grade (A, B, C, D, F)")
    confidence: confloat(ge=0.0, le=1.0) = Field(..., description="Model confidence")
    recommended_action: str = Field(..., description="Recommended next action")
    key_factors: List[Dict[str, Any]] = Field(..., description="Key factors influencing score")
    estimated_deal_value: float = Field(..., ge=0, description="Estimated deal value")
    expected_close_date: Optional[str] = Field(None, description="Expected close date")
    model_version: str = Field(..., description="Model version used")
    scored_at: datetime = Field(default_factory=datetime.utcnow)


class PipelineForecastRequest(BaseModel):
    """Request model for pipeline forecasting."""
    forecast_months: int = Field(3, ge=1, le=12, description="Number of months to forecast")
    include_confidence_intervals: bool = Field(True, description="Include confidence intervals")
    deal_stages: Optional[List[DealStage]] = Field(None, description="Specific deal stages to include")

    class Config:
        json_schema_extra = {
            "example": {
                "forecast_months": 6,
                "include_confidence_intervals": True,
                "deal_stages": ["qualification", "proposal", "negotiation"]
            }
        }


class PipelineForecastResponse(BaseModel):
    """Response model for pipeline forecasting."""
    forecast: List[Dict[str, Any]] = Field(..., description="Monthly forecast data")
    total_predicted_revenue: float = Field(..., ge=0, description="Total predicted revenue")
    confidence_level: confloat(ge=0.0, le=1.0) = Field(..., description="Overall confidence level")
    model_accuracy: Dict[str, float] = Field(..., description="Model accuracy metrics")
    trends: Dict[str, Any] = Field(..., description="Identified trends")
    recommendations: List[str] = Field(..., description="Strategic recommendations")
    forecasted_at: datetime = Field(default_factory=datetime.utcnow)


class LeadEnrichmentRequest(BaseModel):
    """Request model for lead enrichment."""
    email: Optional[EmailStr] = Field(None, description="Email address to enrich")
    domain: Optional[str] = Field(None, description="Company domain to enrich")
    company_name: Optional[str] = Field(None, description="Company name to enrich")

    @validator('email', 'domain', 'company_name')
    def at_least_one_field(cls, v, values):
        """Ensure at least one field is provided."""
        if not any([values.get('email'), values.get('domain'), v]):
            raise ValueError('At least one of email, domain, or company_name must be provided')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "email": "contact@example.com",
                "domain": "example.com"
            }
        }


class LeadEnrichmentResponse(BaseModel):
    """Response model for lead enrichment."""
    enriched_data: Dict[str, Any] = Field(..., description="Enriched lead data")
    data_sources: List[str] = Field(..., description="Data sources used")
    confidence_score: confloat(ge=0.0, le=1.0) = Field(..., description="Data confidence score")
    enriched_at: datetime = Field(default_factory=datetime.utcnow)


class ChurnPredictionRequest(BaseModel):
    """Request model for churn prediction."""
    customer_id: str = Field(..., min_length=1, description="Customer ID")
    months_as_customer: int = Field(..., ge=0, description="Months as customer")
    total_revenue: float = Field(..., ge=0, description="Total revenue from customer")
    average_deal_size: float = Field(..., ge=0, description="Average deal size")
    deals_won: int = Field(..., ge=0, description="Number of deals won")
    support_tickets: int = Field(0, ge=0, description="Number of support tickets")
    nps_score: Optional[int] = Field(None, ge=-100, le=100, description="Net Promoter Score")
    days_since_last_purchase: int = Field(0, ge=0, description="Days since last purchase")
    product_usage_score: confloat(ge=0.0, le=100.0) = Field(..., description="Product usage score")
    engagement_score: confloat(ge=0.0, le=100.0) = Field(..., description="Engagement score")
    contract_value: float = Field(..., ge=0, description="Current contract value")
    contract_end_date: Optional[datetime] = Field(None, description="Contract end date")

    class Config:
        json_schema_extra = {
            "example": {
                "customer_id": "CUST-12345",
                "months_as_customer": 18,
                "total_revenue": 150000.0,
                "average_deal_size": 25000.0,
                "deals_won": 6,
                "support_tickets": 12,
                "nps_score": 45,
                "days_since_last_purchase": 45,
                "product_usage_score": 65.0,
                "engagement_score": 70.0,
                "contract_value": 50000.0
            }
        }


class ChurnPredictionResponse(BaseModel):
    """Response model for churn prediction."""
    customer_id: str
    churn_probability: confloat(ge=0.0, le=1.0) = Field(..., description="Probability of churn")
    risk_level: ChurnRisk = Field(..., description="Churn risk level")
    key_risk_factors: List[Dict[str, Any]] = Field(..., description="Key risk factors")
    recommended_actions: List[str] = Field(..., description="Recommended retention actions")
    estimated_ltv: float = Field(..., ge=0, description="Estimated lifetime value")
    predicted_churn_date: Optional[str] = Field(None, description="Predicted churn date")
    confidence: confloat(ge=0.0, le=1.0) = Field(..., description="Prediction confidence")
    predicted_at: datetime = Field(default_factory=datetime.utcnow)


class OutreachAutomationRequest(BaseModel):
    """Request model for automated outreach."""
    lead_ids: List[str] = Field(..., min_items=1, description="List of lead IDs")
    campaign_type: str = Field(..., description="Campaign type")
    personalization_level: str = Field("medium", description="Personalization level (low/medium/high)")
    schedule_time: Optional[datetime] = Field(None, description="Scheduled send time")

    class Config:
        json_schema_extra = {
            "example": {
                "lead_ids": ["LEAD-001", "LEAD-002"],
                "campaign_type": "product_demo",
                "personalization_level": "high",
                "schedule_time": "2026-06-27T10:00:00Z"
            }
        }


class OutreachAutomationResponse(BaseModel):
    """Response model for automated outreach."""
    campaign_id: str = Field(..., description="Campaign ID")
    leads_processed: int = Field(..., ge=0, description="Number of leads processed")
    emails_scheduled: int = Field(..., ge=0, description="Number of emails scheduled")
    estimated_send_time: datetime = Field(..., description="Estimated send time")
    personalization_tokens: Dict[str, int] = Field(..., description="Personalization tokens used")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DashboardInsightsResponse(BaseModel):
    """Response model for dashboard insights."""
    overview: Dict[str, Any] = Field(..., description="Overview metrics")
    pipeline_health: Dict[str, Any] = Field(..., description="Pipeline health metrics")
    top_leads: List[Dict[str, Any]] = Field(..., description="Top scoring leads")
    churn_alerts: List[Dict[str, Any]] = Field(..., description="Churn risk alerts")
    revenue_forecast: Dict[str, Any] = Field(..., description="Revenue forecast")
    performance_metrics: Dict[str, Any] = Field(..., description="Performance metrics")
    recommendations: List[str] = Field(..., description="Strategic recommendations")
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# Database Models
class Lead(Base):
    """Lead database model."""
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(String(100), unique=True, index=True, nullable=False)
    company_name = Column(String(255), nullable=False)
    industry = Column(String(50), nullable=False)
    company_size = Column(Integer, nullable=False)
    annual_revenue = Column(Float, nullable=False)
    website_visits = Column(Integer, default=0)
    email_opens = Column(Integer, default=0)
    email_clicks = Column(Integer, default=0)
    content_downloads = Column(Integer, default=0)
    demo_requested = Column(Boolean, default=False)
    contact_name = Column(String(255), nullable=False)
    contact_email = Column(String(255), nullable=False, index=True)
    contact_title = Column(String(255), nullable=False)
    lead_source = Column(String(100), nullable=False)
    days_since_first_contact = Column(Integer, default=0)
    score = Column(Float)
    probability_to_close = Column(Float)
    grade = Column(String(10))
    status = Column(String(50), default=LeadStatus.NEW.value)
    enriched_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Deal(Base):
    """Deal database model."""
    __tablename__ = "deals"

    id = Column(Integer, primary_key=True, index=True)
    deal_id = Column(String(100), unique=True, index=True, nullable=False)
    lead_id = Column(String(100), index=True)
    company_name = Column(String(255), nullable=False)
    deal_value = Column(Float, nullable=False)
    stage = Column(String(50), nullable=False)
    probability = Column(Float)
    expected_close_date = Column(DateTime)
    actual_close_date = Column(DateTime)
    owner = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Customer(Base):
    """Customer database model."""
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String(100), unique=True, index=True, nullable=False)
    company_name = Column(String(255), nullable=False)
    months_as_customer = Column(Integer, nullable=False)
    total_revenue = Column(Float, nullable=False)
    average_deal_size = Column(Float, nullable=False)
    deals_won = Column(Integer, nullable=False)
    support_tickets = Column(Integer, default=0)
    nps_score = Column(Integer)
    days_since_last_purchase = Column(Integer, default=0)
    product_usage_score = Column(Float)
    engagement_score = Column(Float)
    contract_value = Column(Float)
    contract_end_date = Column(DateTime)
    churn_probability = Column(Float)
    churn_risk_level = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PipelineForecast(Base):
    """Pipeline forecast database model."""
    __tablename__ = "pipeline_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    forecast_id = Column(String(100), unique=True, index=True, nullable=False)
    forecast_month = Column(DateTime, nullable=False)
    predicted_revenue = Column(Float, nullable=False)
    confidence_lower = Column(Float)
    confidence_upper = Column(Float)
    model_accuracy = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)


class Campaign(Base):
    """Outreach campaign database model."""
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(String(100), unique=True, index=True, nullable=False)
    campaign_type = Column(String(100), nullable=False)
    leads_targeted = Column(Integer, nullable=False)
    emails_sent = Column(Integer, default=0)
    emails_opened = Column(Integer, default=0)
    emails_clicked = Column(Integer, default=0)
    responses = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    status = Column(String(50), default="scheduled")
    scheduled_time = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ModelMetrics(Base):
    """Model metrics database model for tracking ML model performance."""
    __tablename__ = "model_metrics"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False)
    model_version = Column(String(50), nullable=False)
    accuracy = Column(Float)
    precision = Column(Float)
    recall = Column(Float)
    f1_score = Column(Float)
    roc_auc = Column(Float)
    mae = Column(Float)
    rmse = Column(Float)
    training_samples = Column(Integer)
    feature_importance = Column(JSON)
    hyperparameters = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
