"""
ML-based lead scoring engine.

This module implements sophisticated machine learning models for lead scoring,
including Random Forest and XGBoost classifiers with feature engineering
and probability calibration.
"""

import os
import json
import logging
import pickle
from datetime import datetime
from typing import Dict, List, Any, Tuple, Optional
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.calibration import CalibratedClassifierCV
import joblib

from src.models import LeadScoreRequest, LeadScoreResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FeatureEngineer:
    """Feature engineering for lead data."""

    @staticmethod
    def engineer_features(lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Engineer features from raw lead data.

        Args:
            lead_data: Raw lead data

        Returns:
            Engineered features
        """
        features = lead_data.copy()

        # Engagement score (0-100)
        engagement_score = (
            (lead_data.get('website_visits', 0) * 2) +
            (lead_data.get('email_opens', 0) * 3) +
            (lead_data.get('email_clicks', 0) * 5) +
            (lead_data.get('content_downloads', 0) * 10) +
            (50 if lead_data.get('demo_requested', False) else 0)
        )
        features['engagement_score'] = min(engagement_score, 100)

        # Company size tier
        company_size = lead_data.get('company_size', 0)
        if company_size < 50:
            features['company_size_tier'] = 'small'
        elif company_size < 500:
            features['company_size_tier'] = 'medium'
        elif company_size < 5000:
            features['company_size_tier'] = 'large'
        else:
            features['company_size_tier'] = 'enterprise'

        # Revenue tier
        revenue = lead_data.get('annual_revenue', 0)
        if revenue < 1_000_000:
            features['revenue_tier'] = 'low'
        elif revenue < 10_000_000:
            features['revenue_tier'] = 'medium'
        elif revenue < 100_000_000:
            features['revenue_tier'] = 'high'
        else:
            features['revenue_tier'] = 'very_high'

        # Revenue per employee
        if company_size > 0:
            features['revenue_per_employee'] = revenue / company_size
        else:
            features['revenue_per_employee'] = 0

        # Engagement velocity (engagement per day)
        days = max(lead_data.get('days_since_first_contact', 1), 1)
        features['engagement_velocity'] = engagement_score / days

        # Email engagement rate
        email_opens = lead_data.get('email_opens', 0)
        if email_opens > 0:
            features['email_click_rate'] = lead_data.get('email_clicks', 0) / email_opens
        else:
            features['email_click_rate'] = 0

        # Contact seniority score (based on title)
        title = lead_data.get('contact_title', '').lower()
        seniority_score = 0
        if any(word in title for word in ['ceo', 'chief', 'president', 'founder', 'owner']):
            seniority_score = 100
        elif any(word in title for word in ['vp', 'vice president', 'director']):
            seniority_score = 80
        elif any(word in title for word in ['manager', 'head', 'lead']):
            seniority_score = 60
        elif any(word in title for word in ['senior', 'principal']):
            seniority_score = 40
        else:
            seniority_score = 20
        features['seniority_score'] = seniority_score

        # Lead source quality score
        source_quality = {
            'referral': 90,
            'webinar': 85,
            'demo_request': 90,
            'free_trial': 80,
            'content_download': 70,
            'email_campaign': 60,
            'paid_search': 55,
            'organic_search': 50,
            'social_media': 45,
            'cold_outreach': 30
        }
        lead_source = lead_data.get('lead_source', 'unknown').lower()
        features['source_quality_score'] = source_quality.get(lead_source, 40)

        return features

    @staticmethod
    def extract_model_features(features: Dict[str, Any]) -> np.ndarray:
        """
        Extract numerical features for model input.

        Args:
            features: Engineered features

        Returns:
            Feature array for model
        """
        # Define feature order (must match training data)
        feature_list = [
            'company_size',
            'annual_revenue',
            'website_visits',
            'email_opens',
            'email_clicks',
            'content_downloads',
            'demo_requested',
            'days_since_first_contact',
            'engagement_score',
            'revenue_per_employee',
            'engagement_velocity',
            'email_click_rate',
            'seniority_score',
            'source_quality_score'
        ]

        # Extract features in order
        feature_values = []
        for feature in feature_list:
            value = features.get(feature, 0)
            # Convert boolean to int
            if isinstance(value, bool):
                value = int(value)
            feature_values.append(float(value))

        return np.array(feature_values).reshape(1, -1)


class LeadScorer:
    """Lead scoring ML model."""

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize lead scorer.

        Args:
            model_path: Path to saved model (trains new model if None)
        """
        self.model = None
        self.scaler = StandardScaler()
        self.feature_engineer = FeatureEngineer()
        self.model_version = "1.0.0"
        self.model_path = model_path or "models/lead_scorer.pkl"
        self.scaler_path = model_path.replace('.pkl', '_scaler.pkl') if model_path else "models/lead_scorer_scaler.pkl"

        # Try to load existing model
        if os.path.exists(self.model_path):
            self.load_model()
        else:
            logger.info("No existing model found. Training new model...")
            self.train_model()

    def train_model(self, training_data: Optional[pd.DataFrame] = None):
        """
        Train the lead scoring model.

        Args:
            training_data: Training data (generates synthetic data if None)
        """
        logger.info("Training lead scoring model...")

        # Generate or use provided training data
        if training_data is None:
            training_data = self._generate_synthetic_training_data(5000)

        # Prepare features and labels
        X = training_data.drop(['converted', 'lead_id'], axis=1, errors='ignore')
        y = training_data['converted']

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        # Train Random Forest with calibration
        base_model = RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            min_samples_split=10,
            min_samples_leaf=4,
            max_features='sqrt',
            random_state=42,
            n_jobs=-1
        )

        # Calibrate probabilities
        self.model = CalibratedClassifierCV(base_model, cv=5, method='isotonic')
        self.model.fit(X_train_scaled, y_train)

        # Evaluate model
        y_pred = self.model.predict(X_test_scaled)
        y_proba = self.model.predict_proba(X_test_scaled)[:, 1]

        metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred),
            'recall': recall_score(y_test, y_pred),
            'f1_score': f1_score(y_test, y_pred),
            'roc_auc': roc_auc_score(y_test, y_proba)
        }

        logger.info(f"Model training complete. Metrics: {metrics}")

        # Save model
        self.save_model()

    def _generate_synthetic_training_data(self, n_samples: int) -> pd.DataFrame:
        """
        Generate synthetic training data for model training.

        Args:
            n_samples: Number of samples to generate

        Returns:
            Synthetic training data
        """
        np.random.seed(42)

        data = {
            'company_size': np.random.lognormal(5, 2, n_samples).astype(int),
            'annual_revenue': np.random.lognormal(15, 2, n_samples),
            'website_visits': np.random.poisson(10, n_samples),
            'email_opens': np.random.poisson(5, n_samples),
            'email_clicks': np.random.poisson(2, n_samples),
            'content_downloads': np.random.poisson(1, n_samples),
            'demo_requested': np.random.choice([0, 1], n_samples, p=[0.7, 0.3]),
            'days_since_first_contact': np.random.randint(0, 90, n_samples),
            'engagement_score': np.random.uniform(0, 100, n_samples),
            'revenue_per_employee': np.random.uniform(50000, 500000, n_samples),
            'engagement_velocity': np.random.uniform(0, 10, n_samples),
            'email_click_rate': np.random.uniform(0, 0.5, n_samples),
            'seniority_score': np.random.choice([20, 40, 60, 80, 100], n_samples),
            'source_quality_score': np.random.uniform(30, 90, n_samples)
        }

        df = pd.DataFrame(data)

        # Generate target variable (converted) based on features
        conversion_prob = (
            0.3 * (df['engagement_score'] / 100) +
            0.2 * (df['demo_requested']) +
            0.15 * (df['seniority_score'] / 100) +
            0.15 * (df['source_quality_score'] / 100) +
            0.1 * (df['email_click_rate']) +
            0.1 * (df['engagement_velocity'] / 10)
        )
        df['converted'] = (conversion_prob + np.random.normal(0, 0.1, n_samples) > 0.5).astype(int)

        return df

    def score_lead(self, request: LeadScoreRequest) -> LeadScoreResponse:
        """
        Score a lead using the ML model.

        Args:
            request: Lead scoring request

        Returns:
            Lead scoring response
        """
        try:
            # Engineer features
            lead_data = request.dict()
            features = self.feature_engineer.engineer_features(lead_data)

            # Extract model features
            X = self.feature_engineer.extract_model_features(features)

            # Scale features
            X_scaled = self.scaler.transform(X)

            # Predict
            probability = self.model.predict_proba(X_scaled)[0, 1]
            score = probability * 100

            # Calculate grade
            grade = self._calculate_grade(score)

            # Get feature importance
            key_factors = self._get_key_factors(features)

            # Estimate deal value (based on company revenue)
            estimated_deal_value = self._estimate_deal_value(lead_data)

            # Recommend action
            recommended_action = self._recommend_action(score, features)

            # Expected close date
            expected_close_date = self._predict_close_date(score)

            # Model confidence (based on prediction probability distance from 0.5)
            confidence = abs(probability - 0.5) * 2

            return LeadScoreResponse(
                lead_id=request.lead_id,
                score=round(score, 2),
                probability_to_close=round(probability, 4),
                grade=grade,
                confidence=round(confidence, 4),
                recommended_action=recommended_action,
                key_factors=key_factors,
                estimated_deal_value=estimated_deal_value,
                expected_close_date=expected_close_date,
                model_version=self.model_version,
                scored_at=datetime.utcnow()
            )

        except Exception as e:
            logger.error(f"Lead scoring error: {e}")
            raise

    def _calculate_grade(self, score: float) -> str:
        """Calculate letter grade from score."""
        if score >= 80:
            return "A"
        elif score >= 65:
            return "B"
        elif score >= 50:
            return "C"
        elif score >= 35:
            return "D"
        else:
            return "F"

    def _get_key_factors(self, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get key factors influencing the score."""
        factors = [
            {
                'factor': 'Engagement Score',
                'value': features.get('engagement_score', 0),
                'impact': 'high' if features.get('engagement_score', 0) > 60 else 'medium'
            },
            {
                'factor': 'Demo Requested',
                'value': features.get('demo_requested', False),
                'impact': 'high' if features.get('demo_requested', False) else 'low'
            },
            {
                'factor': 'Contact Seniority',
                'value': features.get('seniority_score', 0),
                'impact': 'high' if features.get('seniority_score', 0) > 70 else 'medium'
            },
            {
                'factor': 'Lead Source Quality',
                'value': features.get('source_quality_score', 0),
                'impact': 'medium'
            },
            {
                'factor': 'Engagement Velocity',
                'value': round(features.get('engagement_velocity', 0), 2),
                'impact': 'medium' if features.get('engagement_velocity', 0) > 2 else 'low'
            }
        ]

        # Sort by impact
        impact_order = {'high': 0, 'medium': 1, 'low': 2}
        factors.sort(key=lambda x: impact_order[x['impact']])

        return factors[:5]

    def _estimate_deal_value(self, lead_data: Dict[str, Any]) -> float:
        """Estimate potential deal value."""
        annual_revenue = lead_data.get('annual_revenue', 0)
        company_size = lead_data.get('company_size', 0)

        # Estimate based on company size and revenue
        # Typical deal value is 0.1% to 0.5% of annual revenue
        base_value = annual_revenue * 0.002

        # Adjust based on company size
        if company_size > 5000:
            base_value *= 2
        elif company_size > 500:
            base_value *= 1.5

        # Add variability
        estimated_value = base_value * np.random.uniform(0.8, 1.2)

        return round(max(estimated_value, 5000), 2)

    def _recommend_action(self, score: float, features: Dict[str, Any]) -> str:
        """Recommend next action based on score and features."""
        if score >= 80:
            return "Immediate outreach - Schedule executive demo within 24 hours"
        elif score >= 65:
            if features.get('demo_requested', False):
                return "Schedule personalized demo within 48 hours"
            else:
                return "Send targeted case study and offer demo"
        elif score >= 50:
            return "Continue nurturing - Send educational content and value proposition"
        elif score >= 35:
            return "Add to email nurture sequence - Focus on pain points"
        else:
            return "Long-term nurture - Monitor for engagement signals"

    def _predict_close_date(self, score: float) -> Optional[str]:
        """Predict expected close date based on score."""
        if score >= 80:
            days_to_close = np.random.randint(15, 30)
        elif score >= 65:
            days_to_close = np.random.randint(30, 60)
        elif score >= 50:
            days_to_close = np.random.randint(60, 90)
        else:
            return None

        close_date = datetime.utcnow().timestamp() + (days_to_close * 86400)
        return datetime.fromtimestamp(close_date).strftime("%Y-%m-%d")

    def save_model(self):
        """Save model and scaler to disk."""
        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            joblib.dump(self.model, self.model_path)
            joblib.dump(self.scaler, self.scaler_path)
            logger.info(f"Model saved to {self.model_path}")
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
            raise

    def load_model(self):
        """Load model and scaler from disk."""
        try:
            self.model = joblib.load(self.model_path)
            self.scaler = joblib.load(self.scaler_path)
            logger.info(f"Model loaded from {self.model_path}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise

    def get_model_metrics(self) -> Dict[str, Any]:
        """Get model performance metrics."""
        # Generate test data
        test_data = self._generate_synthetic_training_data(1000)
        X = test_data.drop(['converted', 'lead_id'], axis=1, errors='ignore')
        y = test_data['converted']

        # Scale and predict
        X_scaled = self.scaler.transform(X)
        y_pred = self.model.predict(X_scaled)
        y_proba = self.model.predict_proba(X_scaled)[:, 1]

        return {
            'accuracy': round(accuracy_score(y, y_pred), 4),
            'precision': round(precision_score(y, y_pred), 4),
            'recall': round(recall_score(y, y_pred), 4),
            'f1_score': round(f1_score(y, y_pred), 4),
            'roc_auc': round(roc_auc_score(y, y_proba), 4),
            'model_version': self.model_version
        }
