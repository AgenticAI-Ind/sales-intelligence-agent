# API Documentation

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, the API supports API key authentication. Include your API key in the request header:

```
X-API-Key: your_api_key_here
```

## Response Format

All API responses follow this standard format:

**Success Response:**
```json
{
  "data": {...},
  "timestamp": "2026-06-26T10:30:00Z"
}
```

**Error Response:**
```json
{
  "error": "Error message",
  "detail": "Detailed error information",
  "timestamp": "2026-06-26T10:30:00Z"
}
```

## Endpoints

### 1. Lead Scoring

#### POST /score-lead

Score a lead and get conversion probability.

**Request Body:**
```json
{
  "company_name": "Acme Corporation",
  "industry": "technology",
  "company_size": 500,
  "annual_revenue": 10000000.0,
  "website_visits": 15,
  "email_opens": 8,
  "email_clicks": 3,
  "content_downloads": 2,
  "demo_requested": true,
  "contact_name": "John Doe",
  "contact_email": "john.doe@acme.com",
  "contact_title": "VP of Engineering",
  "lead_source": "webinar",
  "days_since_first_contact": 7
}
```

**Response:**
```json
{
  "lead_id": null,
  "score": 87.3,
  "probability_to_close": 0.873,
  "grade": "A",
  "confidence": 0.746,
  "recommended_action": "Schedule personalized demo within 48 hours",
  "key_factors": [
    {
      "factor": "Demo Requested",
      "value": true,
      "impact": "high"
    },
    {
      "factor": "Engagement Score",
      "value": 85.0,
      "impact": "high"
    }
  ],
  "estimated_deal_value": 42500.0,
  "expected_close_date": "2026-07-20",
  "model_version": "1.0.0",
  "scored_at": "2026-06-26T10:30:00Z"
}
```

**Status Codes:**
- 200: Success
- 422: Validation Error
- 500: Internal Server Error

---

### 2. Pipeline Forecasting

#### POST /forecast-pipeline

Generate revenue forecast for upcoming months.

**Request Body:**
```json
{
  "forecast_months": 6,
  "include_confidence_intervals": true,
  "deal_stages": ["qualification", "proposal", "negotiation"]
}
```

**Response:**
```json
{
  "forecast": [
    {
      "month": "2026-07",
      "predicted_revenue": 385000.0,
      "confidence_lower": 325000.0,
      "confidence_upper": 445000.0
    },
    {
      "month": "2026-08",
      "predicted_revenue": 410000.0,
      "confidence_lower": 350000.0,
      "confidence_upper": 470000.0
    }
  ],
  "total_predicted_revenue": 2450000.0,
  "confidence_level": 0.89,
  "model_accuracy": {
    "mae": 12450.0,
    "rmse": 18230.0,
    "r2": 0.91,
    "mape": 8.3
  },
  "trends": {
    "direction": "increasing",
    "percentage_change": 12.5,
    "average_monthly_revenue": 408333.0,
    "peak_month": "2026-09",
    "lowest_month": "2026-07"
  },
  "recommendations": [
    "Pipeline showing positive growth of 12.5% - consider increasing sales capacity",
    "Peak season approaching in 2026-09 - prepare resources"
  ],
  "forecasted_at": "2026-06-26T10:30:00Z"
}
```

**Status Codes:**
- 200: Success
- 422: Validation Error
- 500: Internal Server Error

---

### 3. Lead Enrichment

#### POST /enrich-lead

Enrich lead data from external sources.

**Request Body:**
```json
{
  "email": "contact@acme.com",
  "domain": "acme.com",
  "company_name": "Acme Corporation"
}
```

**Response:**
```json
{
  "enriched_data": {
    "person": {
      "name": "John Doe",
      "title": "VP of Engineering",
      "seniority": "executive",
      "location": "San Francisco, CA",
      "linkedin": "https://linkedin.com/in/johndoe",
      "twitter": "https://twitter.com/johndoe"
    },
    "company": {
      "name": "Acme Corporation",
      "domain": "acme.com",
      "industry": "Technology",
      "employee_count": 500,
      "annual_revenue": 50000000,
      "founded": 2015,
      "location": "San Francisco, CA",
      "description": "Leading technology company",
      "technologies": ["Python", "AWS", "React"]
    },
    "enrichment_metadata": {
      "sources_used": ["email_enrichment", "domain_enrichment"],
      "enrichment_date": "2026-06-26T10:30:00Z",
      "fields_enriched": ["person", "company"]
    }
  },
  "data_sources": ["email_enrichment", "domain_enrichment"],
  "confidence_score": 0.85,
  "enriched_at": "2026-06-26T10:30:00Z"
}
```

**Status Codes:**
- 200: Success
- 422: Validation Error (at least one field required)
- 500: Internal Server Error

---

### 4. Churn Prediction

#### POST /predict-churn

Predict customer churn risk.

**Request Body:**
```json
{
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
  "contract_value": 50000.0,
  "contract_end_date": "2027-01-15T00:00:00Z"
}
```

**Response:**
```json
{
  "customer_id": "CUST-12345",
  "churn_probability": 0.423,
  "risk_level": "medium",
  "key_risk_factors": [
    {
      "factor": "Declining Health Score",
      "value": 67.5,
      "severity": "medium",
      "description": "Product usage and engagement need improvement"
    },
    {
      "factor": "Low Purchase Recency",
      "value": 45,
      "severity": "high",
      "description": "No purchases in 45 days"
    }
  ],
  "recommended_actions": [
    "Launch product adoption program with hands-on training",
    "Schedule quarterly business review to discuss usage and ROI",
    "Offer limited-time upgrade promotion or renewal incentive"
  ],
  "estimated_ltv": 225000.0,
  "predicted_churn_date": "2026-09-15",
  "confidence": 0.846,
  "predicted_at": "2026-06-26T10:30:00Z"
}
```

**Status Codes:**
- 200: Success
- 422: Validation Error
- 500: Internal Server Error

---

### 5. Dashboard Insights

#### GET /insights/dashboard

Get comprehensive sales analytics dashboard.

**Response:**
```json
{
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
    }
  ],
  "churn_alerts": [
    {
      "customer": "Enterprise Client A",
      "risk_level": "high",
      "churn_probability": 0.68,
      "ltv": 450000,
      "action": "Schedule intervention call"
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
    "Address churn risk for 3 high-value customers (total LTV $850K)"
  ],
  "generated_at": "2026-06-26T10:30:00Z"
}
```

**Status Codes:**
- 200: Success
- 500: Internal Server Error

---

### 6. Outreach Automation

#### POST /automate-outreach

Create automated outreach campaign.

**Request Body:**
```json
{
  "lead_ids": ["LEAD-001", "LEAD-002", "LEAD-003"],
  "campaign_type": "product_demo",
  "personalization_level": "high",
  "schedule_time": "2026-06-27T10:00:00Z"
}
```

**Response:**
```json
{
  "campaign_id": "CAMP-20260626103000",
  "leads_processed": 3,
  "emails_scheduled": 3,
  "estimated_send_time": "2026-06-27T10:00:00Z",
  "personalization_tokens": {
    "company_name": 3,
    "contact_name": 3,
    "industry": 3,
    "pain_points": 3
  },
  "created_at": "2026-06-26T10:30:00Z"
}
```

**Status Codes:**
- 200: Success
- 422: Validation Error
- 500: Internal Server Error

---

### 7. Model Metrics

#### GET /models/metrics

Get ML model performance metrics.

**Response:**
```json
{
  "models": {
    "lead_scorer": {
      "accuracy": 0.923,
      "precision": 0.897,
      "recall": 0.912,
      "f1_score": 0.904,
      "roc_auc": 0.948,
      "model_version": "1.0.0"
    },
    "pipeline_forecaster": {
      "mae": 12450.0,
      "rmse": 18230.0,
      "r2": 0.91,
      "mape": 8.3
    },
    "churn_predictor": {
      "accuracy": 0.889,
      "precision": 0.864,
      "recall": 0.892,
      "f1_score": 0.878,
      "roc_auc": 0.931,
      "model_version": "1.0.0"
    }
  },
  "timestamp": "2026-06-26T10:30:00Z"
}
```

**Status Codes:**
- 200: Success
- 500: Internal Server Error

---

### 8. Health Check

#### GET /health

Check system health status.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-06-26T10:30:00Z",
  "services": {
    "database": {
      "postgres": true,
      "redis": true,
      "details": {
        "postgres": "Connected",
        "redis": "Connected"
      }
    },
    "cache": {
      "status": "healthy",
      "stats": {
        "used_memory_human": "2.5M",
        "connected_clients": 5,
        "keyspace_hits": 1250,
        "keyspace_misses": 150,
        "hit_rate": 0.893
      }
    },
    "ml_models": {
      "lead_scorer": true,
      "pipeline_forecaster": true,
      "churn_predictor": true
    },
    "crm": {
      "salesforce": {
        "status": "healthy",
        "message": "Connected"
      },
      "hubspot": {
        "status": "not_configured",
        "message": "No credentials"
      }
    }
  }
}
```

**Status Codes:**
- 200: Healthy
- 503: Unhealthy/Degraded

---

## Rate Limiting

API requests are rate limited to:
- 100 requests per minute (default)
- 1000 requests per hour

Rate limit headers are included in responses:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1719396000
```

## Error Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 422 | Validation Error |
| 429 | Too Many Requests |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

## Pagination

For endpoints that return lists, pagination is supported:

**Query Parameters:**
- `page`: Page number (default: 1)
- `per_page`: Items per page (default: 50, max: 100)

**Response Headers:**
```
X-Total-Count: 1250
X-Page: 1
X-Per-Page: 50
X-Total-Pages: 25
```

## Webhooks

Configure webhooks to receive real-time notifications:

**Webhook Events:**
- `lead.scored`: When a lead is scored
- `deal.forecast`: When forecast is generated
- `customer.churn_alert`: When churn risk is detected
- `campaign.completed`: When outreach campaign completes

**Webhook Payload:**
```json
{
  "event": "lead.scored",
  "timestamp": "2026-06-26T10:30:00Z",
  "data": {
    "lead_id": "LEAD-12345",
    "score": 87.3,
    "grade": "A"
  }
}
```
