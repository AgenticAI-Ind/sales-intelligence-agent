"""
Integration tests for FastAPI endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime

from src.main import app
from src.models import IndustryType


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_check(self, client):
        """Test health check returns 200."""
        response = client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert "status" in data
        assert "services" in data
        assert "database" in data["services"]
        assert "ml_models" in data["services"]


class TestLeadScoringEndpoint:
    """Test lead scoring endpoint."""

    @pytest.fixture
    def lead_score_request(self):
        """Create sample lead score request."""
        return {
            "company_name": "Test Corp",
            "industry": "technology",
            "company_size": 500,
            "annual_revenue": 10000000.0,
            "website_visits": 15,
            "email_opens": 8,
            "email_clicks": 3,
            "content_downloads": 2,
            "demo_requested": True,
            "contact_name": "John Doe",
            "contact_email": "john.doe@testcorp.com",
            "contact_title": "VP of Engineering",
            "lead_source": "webinar",
            "days_since_first_contact": 7
        }

    def test_score_lead_success(self, client, lead_score_request):
        """Test successful lead scoring."""
        response = client.post("/score-lead", json=lead_score_request)
        assert response.status_code == 200

        data = response.json()
        assert "score" in data
        assert "probability_to_close" in data
        assert "grade" in data
        assert "confidence" in data
        assert "recommended_action" in data
        assert "key_factors" in data
        assert "estimated_deal_value" in data
        assert "model_version" in data

        # Validate value ranges
        assert 0 <= data["score"] <= 100
        assert 0 <= data["probability_to_close"] <= 1
        assert data["grade"] in ['A', 'B', 'C', 'D', 'F']
        assert 0 <= data["confidence"] <= 1
        assert data["estimated_deal_value"] > 0

    def test_score_lead_validation(self, client):
        """Test input validation."""
        # Missing required field
        invalid_request = {
            "company_name": "Test Corp",
            "industry": "technology",
            # Missing company_size
        }

        response = client.post("/score-lead", json=invalid_request)
        assert response.status_code == 422  # Validation error

    def test_score_lead_invalid_email(self, client, lead_score_request):
        """Test invalid email validation."""
        lead_score_request["contact_email"] = "invalid-email"

        response = client.post("/score-lead", json=lead_score_request)
        assert response.status_code == 422

    def test_score_lead_negative_values(self, client, lead_score_request):
        """Test negative value validation."""
        lead_score_request["company_size"] = -10

        response = client.post("/score-lead", json=lead_score_request)
        assert response.status_code == 422


class TestPipelineForecastingEndpoint:
    """Test pipeline forecasting endpoint."""

    @pytest.fixture
    def forecast_request(self):
        """Create sample forecast request."""
        return {
            "forecast_months": 6,
            "include_confidence_intervals": True
        }

    def test_forecast_pipeline_success(self, client, forecast_request):
        """Test successful pipeline forecasting."""
        response = client.post("/forecast-pipeline", json=forecast_request)
        assert response.status_code == 200

        data = response.json()
        assert "forecast" in data
        assert "total_predicted_revenue" in data
        assert "confidence_level" in data
        assert "model_accuracy" in data
        assert "trends" in data
        assert "recommendations" in data

        # Validate forecast structure
        assert len(data["forecast"]) == forecast_request["forecast_months"]
        for month_forecast in data["forecast"]:
            assert "month" in month_forecast
            assert "predicted_revenue" in month_forecast
            assert month_forecast["predicted_revenue"] > 0

        # Validate value ranges
        assert data["total_predicted_revenue"] > 0
        assert 0 <= data["confidence_level"] <= 1

    def test_forecast_different_months(self, client):
        """Test forecasting with different month counts."""
        for months in [1, 3, 6, 12]:
            response = client.post(
                "/forecast-pipeline",
                json={"forecast_months": months}
            )
            assert response.status_code == 200

            data = response.json()
            assert len(data["forecast"]) == months

    def test_forecast_validation(self, client):
        """Test forecast validation."""
        # Invalid month count (too high)
        response = client.post(
            "/forecast-pipeline",
            json={"forecast_months": 24}
        )
        assert response.status_code == 422


class TestLeadEnrichmentEndpoint:
    """Test lead enrichment endpoint."""

    def test_enrich_by_email(self, client):
        """Test enrichment by email."""
        request = {
            "email": "contact@example.com"
        }

        response = client.post("/enrich-lead", json=request)
        assert response.status_code == 200

        data = response.json()
        assert "enriched_data" in data
        assert "data_sources" in data
        assert "confidence_score" in data
        assert 0 <= data["confidence_score"] <= 1

    def test_enrich_by_domain(self, client):
        """Test enrichment by domain."""
        request = {
            "domain": "example.com"
        }

        response = client.post("/enrich-lead", json=request)
        assert response.status_code == 200

        data = response.json()
        assert "enriched_data" in data

    def test_enrich_by_company_name(self, client):
        """Test enrichment by company name."""
        request = {
            "company_name": "Example Corp"
        }

        response = client.post("/enrich-lead", json=request)
        assert response.status_code == 200

    def test_enrich_validation(self, client):
        """Test that at least one field is required."""
        request = {}  # Empty request

        response = client.post("/enrich-lead", json=request)
        assert response.status_code == 422


class TestChurnPredictionEndpoint:
    """Test churn prediction endpoint."""

    @pytest.fixture
    def churn_request(self):
        """Create sample churn request."""
        return {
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

    def test_predict_churn_success(self, client, churn_request):
        """Test successful churn prediction."""
        response = client.post("/predict-churn", json=churn_request)
        assert response.status_code == 200

        data = response.json()
        assert "customer_id" in data
        assert "churn_probability" in data
        assert "risk_level" in data
        assert "key_risk_factors" in data
        assert "recommended_actions" in data
        assert "estimated_ltv" in data
        assert "confidence" in data

        # Validate value ranges
        assert 0 <= data["churn_probability"] <= 1
        assert data["risk_level"] in ["low", "medium", "high", "critical"]
        assert 0 <= data["confidence"] <= 1
        assert data["estimated_ltv"] > 0

        # Validate arrays
        assert isinstance(data["key_risk_factors"], list)
        assert isinstance(data["recommended_actions"], list)

    def test_predict_churn_high_risk(self, client):
        """Test high-risk customer prediction."""
        high_risk_request = {
            "customer_id": "CUST-RISK",
            "months_as_customer": 24,
            "total_revenue": 200000.0,
            "average_deal_size": 20000.0,
            "deals_won": 10,
            "support_tickets": 50,  # High support tickets
            "nps_score": -50,  # Detractor
            "days_since_last_purchase": 180,  # Long time since purchase
            "product_usage_score": 20.0,  # Low usage
            "engagement_score": 15.0,  # Low engagement
            "contract_value": 60000.0
        }

        response = client.post("/predict-churn", json=high_risk_request)
        assert response.status_code == 200

        data = response.json()
        # Should be high or critical risk
        assert data["risk_level"] in ["high", "critical"]
        assert data["churn_probability"] > 0.4

    def test_predict_churn_low_risk(self, client):
        """Test low-risk customer prediction."""
        low_risk_request = {
            "customer_id": "CUST-SAFE",
            "months_as_customer": 36,
            "total_revenue": 500000.0,
            "average_deal_size": 50000.0,
            "deals_won": 10,
            "support_tickets": 2,  # Few support tickets
            "nps_score": 80,  # Promoter
            "days_since_last_purchase": 15,  # Recent purchase
            "product_usage_score": 95.0,  # High usage
            "engagement_score": 90.0,  # High engagement
            "contract_value": 100000.0
        }

        response = client.post("/predict-churn", json=low_risk_request)
        assert response.status_code == 200

        data = response.json()
        # Should be low or medium risk
        assert data["risk_level"] in ["low", "medium"]


class TestDashboardEndpoint:
    """Test dashboard insights endpoint."""

    def test_get_dashboard_insights(self, client):
        """Test dashboard insights retrieval."""
        response = client.get("/insights/dashboard")
        assert response.status_code == 200

        data = response.json()
        assert "overview" in data
        assert "pipeline_health" in data
        assert "top_leads" in data
        assert "churn_alerts" in data
        assert "revenue_forecast" in data
        assert "performance_metrics" in data
        assert "recommendations" in data

        # Validate structure
        assert isinstance(data["top_leads"], list)
        assert isinstance(data["churn_alerts"], list)
        assert isinstance(data["recommendations"], list)


class TestOutreachEndpoint:
    """Test outreach automation endpoint."""

    def test_automate_outreach(self, client):
        """Test outreach automation."""
        request = {
            "lead_ids": ["LEAD-001", "LEAD-002", "LEAD-003"],
            "campaign_type": "product_demo",
            "personalization_level": "high"
        }

        response = client.post("/automate-outreach", json=request)
        assert response.status_code == 200

        data = response.json()
        assert "campaign_id" in data
        assert "leads_processed" in data
        assert "emails_scheduled" in data
        assert data["leads_processed"] == len(request["lead_ids"])
        assert data["emails_scheduled"] == len(request["lead_ids"])


class TestModelMetricsEndpoint:
    """Test model metrics endpoint."""

    def test_get_model_metrics(self, client):
        """Test model metrics retrieval."""
        response = client.get("/models/metrics")
        assert response.status_code == 200

        data = response.json()
        assert "models" in data
        assert "lead_scorer" in data["models"]
        assert "pipeline_forecaster" in data["models"]
        assert "churn_predictor" in data["models"]

        # Validate metric structure
        for model_metrics in data["models"].values():
            if isinstance(model_metrics, dict):
                # Check that metrics are present and valid
                for metric_name, metric_value in model_metrics.items():
                    if metric_name in ['accuracy', 'precision', 'recall', 'f1_score', 'roc_auc']:
                        assert 0 <= metric_value <= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
