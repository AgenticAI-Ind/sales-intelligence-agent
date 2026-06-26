"""
Unit tests for lead scoring module.
"""

import pytest
import numpy as np
from datetime import datetime

from src.lead_scorer import LeadScorer, FeatureEngineer
from src.models import LeadScoreRequest, IndustryType


class TestFeatureEngineer:
    """Test feature engineering."""

    def test_engineer_features_basic(self):
        """Test basic feature engineering."""
        lead_data = {
            'company_name': 'Test Corp',
            'company_size': 500,
            'annual_revenue': 10000000,
            'website_visits': 10,
            'email_opens': 5,
            'email_clicks': 2,
            'content_downloads': 1,
            'demo_requested': True,
            'contact_title': 'VP of Engineering',
            'lead_source': 'webinar',
            'days_since_first_contact': 7
        }

        engineer = FeatureEngineer()
        features = engineer.engineer_features(lead_data)

        assert 'engagement_score' in features
        assert features['engagement_score'] > 0
        assert 'company_size_tier' in features
        assert 'revenue_tier' in features
        assert 'revenue_per_employee' in features
        assert 'engagement_velocity' in features
        assert 'seniority_score' in features

    def test_engagement_score_calculation(self):
        """Test engagement score calculation."""
        engineer = FeatureEngineer()

        # High engagement
        high_engagement = {
            'website_visits': 20,
            'email_opens': 15,
            'email_clicks': 10,
            'content_downloads': 5,
            'demo_requested': True
        }
        features = engineer.engineer_features(high_engagement)
        assert features['engagement_score'] >= 80

        # Low engagement
        low_engagement = {
            'website_visits': 1,
            'email_opens': 0,
            'email_clicks': 0,
            'content_downloads': 0,
            'demo_requested': False
        }
        features = engineer.engineer_features(low_engagement)
        assert features['engagement_score'] < 20

    def test_company_size_tiers(self):
        """Test company size tier classification."""
        engineer = FeatureEngineer()

        # Small
        features = engineer.engineer_features({'company_size': 20})
        assert features['company_size_tier'] == 'small'

        # Medium
        features = engineer.engineer_features({'company_size': 200})
        assert features['company_size_tier'] == 'medium'

        # Large
        features = engineer.engineer_features({'company_size': 2000})
        assert features['company_size_tier'] == 'large'

        # Enterprise
        features = engineer.engineer_features({'company_size': 10000})
        assert features['company_size_tier'] == 'enterprise'

    def test_seniority_score(self):
        """Test contact seniority scoring."""
        engineer = FeatureEngineer()

        # C-level
        features = engineer.engineer_features({'contact_title': 'CEO'})
        assert features['seniority_score'] == 100

        # VP
        features = engineer.engineer_features({'contact_title': 'VP of Sales'})
        assert features['seniority_score'] == 80

        # Manager
        features = engineer.engineer_features({'contact_title': 'Sales Manager'})
        assert features['seniority_score'] == 60

        # Individual contributor
        features = engineer.engineer_features({'contact_title': 'Sales Rep'})
        assert features['seniority_score'] == 20

    def test_extract_model_features(self):
        """Test model feature extraction."""
        engineer = FeatureEngineer()

        features = {
            'company_size': 500,
            'annual_revenue': 10000000,
            'website_visits': 10,
            'email_opens': 5,
            'email_clicks': 2,
            'content_downloads': 1,
            'demo_requested': True,
            'days_since_first_contact': 7,
            'engagement_score': 75,
            'revenue_per_employee': 20000,
            'engagement_velocity': 10.7,
            'email_click_rate': 0.4,
            'seniority_score': 80,
            'source_quality_score': 85
        }

        feature_array = engineer.extract_model_features(features)

        assert feature_array.shape == (1, 14)
        assert np.all(np.isfinite(feature_array))


class TestLeadScorer:
    """Test lead scoring model."""

    @pytest.fixture
    def lead_scorer(self):
        """Create lead scorer instance."""
        return LeadScorer()

    @pytest.fixture
    def sample_lead_request(self):
        """Create sample lead request."""
        return LeadScoreRequest(
            company_name="Acme Corporation",
            industry=IndustryType.TECHNOLOGY,
            company_size=500,
            annual_revenue=10000000.0,
            website_visits=15,
            email_opens=8,
            email_clicks=3,
            content_downloads=2,
            demo_requested=True,
            contact_name="John Doe",
            contact_email="john.doe@acme.com",
            contact_title="VP of Engineering",
            lead_source="webinar",
            days_since_first_contact=7
        )

    def test_model_initialization(self, lead_scorer):
        """Test model initialization."""
        assert lead_scorer.model is not None
        assert lead_scorer.scaler is not None
        assert lead_scorer.model_version is not None

    def test_score_lead_basic(self, lead_scorer, sample_lead_request):
        """Test basic lead scoring."""
        result = lead_scorer.score_lead(sample_lead_request)

        assert result.score >= 0 and result.score <= 100
        assert result.probability_to_close >= 0 and result.probability_to_close <= 1
        assert result.grade in ['A', 'B', 'C', 'D', 'F']
        assert result.confidence >= 0 and result.confidence <= 1
        assert result.recommended_action is not None
        assert len(result.key_factors) > 0
        assert result.estimated_deal_value > 0
        assert result.model_version is not None

    def test_score_high_quality_lead(self, lead_scorer):
        """Test scoring of high-quality lead."""
        high_quality_lead = LeadScoreRequest(
            company_name="Enterprise Corp",
            industry=IndustryType.TECHNOLOGY,
            company_size=5000,
            annual_revenue=100000000.0,
            website_visits=25,
            email_opens=15,
            email_clicks=10,
            content_downloads=5,
            demo_requested=True,
            contact_name="Jane Smith",
            contact_email="jane.smith@enterprise.com",
            contact_title="Chief Technology Officer",
            lead_source="referral",
            days_since_first_contact=3
        )

        result = lead_scorer.score_lead(high_quality_lead)

        # High quality lead should score well
        assert result.score >= 60
        assert result.grade in ['A', 'B']
        assert 'immediate' in result.recommended_action.lower() or 'demo' in result.recommended_action.lower()

    def test_score_low_quality_lead(self, lead_scorer):
        """Test scoring of low-quality lead."""
        low_quality_lead = LeadScoreRequest(
            company_name="Small Shop",
            industry=IndustryType.OTHER,
            company_size=10,
            annual_revenue=100000.0,
            website_visits=1,
            email_opens=0,
            email_clicks=0,
            content_downloads=0,
            demo_requested=False,
            contact_name="Bob Jones",
            contact_email="bob@smallshop.com",
            contact_title="Employee",
            lead_source="cold_outreach",
            days_since_first_contact=90
        )

        result = lead_scorer.score_lead(low_quality_lead)

        # Low quality lead should score lower
        assert result.score < 70
        assert 'nurture' in result.recommended_action.lower() or 'monitor' in result.recommended_action.lower()

    def test_grade_calculation(self, lead_scorer):
        """Test grade calculation."""
        assert lead_scorer._calculate_grade(90) == 'A'
        assert lead_scorer._calculate_grade(75) == 'B'
        assert lead_scorer._calculate_grade(55) == 'C'
        assert lead_scorer._calculate_grade(40) == 'D'
        assert lead_scorer._calculate_grade(25) == 'F'

    def test_key_factors_extraction(self, lead_scorer):
        """Test key factors extraction."""
        features = {
            'engagement_score': 85,
            'demo_requested': True,
            'seniority_score': 100,
            'source_quality_score': 90,
            'engagement_velocity': 5.0
        }

        factors = lead_scorer._get_key_factors(features)

        assert len(factors) <= 5
        assert all('factor' in f and 'value' in f and 'impact' in f for f in factors)
        # High values should be marked as high impact
        assert any(f['impact'] == 'high' for f in factors)

    def test_deal_value_estimation(self, lead_scorer):
        """Test deal value estimation."""
        # Large company
        large_company = {
            'annual_revenue': 100000000,
            'company_size': 5000
        }
        value = lead_scorer._estimate_deal_value(large_company)
        assert value >= 50000

        # Small company
        small_company = {
            'annual_revenue': 500000,
            'company_size': 20
        }
        value = lead_scorer._estimate_deal_value(small_company)
        assert value >= 5000

    def test_model_metrics(self, lead_scorer):
        """Test model metrics retrieval."""
        metrics = lead_scorer.get_model_metrics()

        assert 'accuracy' in metrics
        assert 'precision' in metrics
        assert 'recall' in metrics
        assert 'f1_score' in metrics
        assert 'roc_auc' in metrics

        # All metrics should be between 0 and 1
        for metric in ['accuracy', 'precision', 'recall', 'f1_score', 'roc_auc']:
            assert 0 <= metrics[metric] <= 1

    def test_model_consistency(self, lead_scorer, sample_lead_request):
        """Test model consistency across multiple calls."""
        result1 = lead_scorer.score_lead(sample_lead_request)
        result2 = lead_scorer.score_lead(sample_lead_request)

        # Same input should produce same output
        assert result1.score == result2.score
        assert result1.probability_to_close == result2.probability_to_close
        assert result1.grade == result2.grade


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
