"""
Customer churn prediction with ML models.

This module implements machine learning models to predict customer churn risk,
identify key risk factors, and recommend retention strategies.
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.calibration import CalibratedClassifierCV
import joblib

from src.models import ChurnPredictionRequest, ChurnPredictionResponse, ChurnRisk

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ChurnFeatureEngineer:
    """Feature engineering for churn prediction."""

    @staticmethod
    def engineer_features(customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Engineer features from customer data.

        Args:
            customer_data: Raw customer data

        Returns:
            Engineered features
        """
        features = customer_data.copy()

        # Customer lifetime value
        months_as_customer = features.get('months_as_customer', 0)
        total_revenue = features.get('total_revenue', 0)

        if months_as_customer > 0:
            features['monthly_revenue'] = total_revenue / months_as_customer
        else:
            features['monthly_revenue'] = 0

        # Deal frequency
        deals_won = features.get('deals_won', 0)
        if months_as_customer > 0:
            features['deals_per_month'] = deals_won / months_as_customer
        else:
            features['deals_per_month'] = 0

        # Support intensity
        support_tickets = features.get('support_tickets', 0)
        if months_as_customer > 0:
            features['tickets_per_month'] = support_tickets / months_as_customer
        else:
            features['tickets_per_month'] = 0

        # Engagement health score
        product_usage = features.get('product_usage_score', 0)
        engagement = features.get('engagement_score', 0)
        features['health_score'] = (product_usage + engagement) / 2

        # Recency score (inverse of days since last purchase)
        days_since_purchase = features.get('days_since_last_purchase', 0)
        if days_since_purchase == 0:
            features['recency_score'] = 100
        else:
            features['recency_score'] = max(0, 100 - (days_since_purchase / 10))

        # Contract urgency (days until contract end)
        contract_end = features.get('contract_end_date')
        if contract_end:
            if isinstance(contract_end, str):
                contract_end = datetime.fromisoformat(contract_end.replace('Z', '+00:00'))
            days_to_end = (contract_end - datetime.utcnow()).days
            features['days_to_contract_end'] = days_to_end
            features['contract_urgency'] = max(0, 100 - days_to_end) if days_to_end > 0 else 100
        else:
            features['days_to_contract_end'] = 365
            features['contract_urgency'] = 0

        # Value tier
        contract_value = features.get('contract_value', 0)
        if contract_value < 10000:
            features['value_tier'] = 'low'
        elif contract_value < 50000:
            features['value_tier'] = 'medium'
        elif contract_value < 100000:
            features['value_tier'] = 'high'
        else:
            features['value_tier'] = 'enterprise'

        # NPS category
        nps_score = features.get('nps_score')
        if nps_score is not None:
            if nps_score >= 50:
                features['nps_category'] = 'promoter'
            elif nps_score >= 0:
                features['nps_category'] = 'passive'
            else:
                features['nps_category'] = 'detractor'
        else:
            features['nps_category'] = 'unknown'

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
        feature_list = [
            'months_as_customer',
            'total_revenue',
            'average_deal_size',
            'deals_won',
            'support_tickets',
            'nps_score',
            'days_since_last_purchase',
            'product_usage_score',
            'engagement_score',
            'contract_value',
            'monthly_revenue',
            'deals_per_month',
            'tickets_per_month',
            'health_score',
            'recency_score',
            'days_to_contract_end',
            'contract_urgency'
        ]

        feature_values = []
        for feature in feature_list:
            value = features.get(feature, 0)
            if value is None:
                value = 0
            feature_values.append(float(value))

        return np.array(feature_values).reshape(1, -1)


class ChurnPredictor:
    """Customer churn prediction ML model."""

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize churn predictor.

        Args:
            model_path: Path to saved model
        """
        self.model = None
        self.scaler = StandardScaler()
        self.feature_engineer = ChurnFeatureEngineer()
        self.model_version = "1.0.0"
        self.model_path = model_path or "models/churn_predictor.pkl"
        self.scaler_path = model_path.replace('.pkl', '_scaler.pkl') if model_path else "models/churn_predictor_scaler.pkl"

        # Try to load existing model
        if os.path.exists(self.model_path):
            self.load_model()
        else:
            logger.info("No existing model found. Training new model...")
            self.train_model()

    def train_model(self, training_data: Optional[pd.DataFrame] = None):
        """
        Train the churn prediction model.

        Args:
            training_data: Training data
        """
        logger.info("Training churn prediction model...")

        # Generate or use provided training data
        if training_data is None:
            training_data = self._generate_synthetic_training_data(3000)

        # Prepare features and labels
        X = training_data.drop(['churned', 'customer_id'], axis=1, errors='ignore')
        y = training_data['churned']

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        # Train Gradient Boosting with calibration
        base_model = GradientBoostingClassifier(
            n_estimators=150,
            learning_rate=0.1,
            max_depth=5,
            min_samples_split=10,
            min_samples_leaf=4,
            subsample=0.8,
            random_state=42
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
        Generate synthetic training data.

        Args:
            n_samples: Number of samples to generate

        Returns:
            Synthetic training data
        """
        np.random.seed(42)

        data = {
            'months_as_customer': np.random.randint(1, 60, n_samples),
            'total_revenue': np.random.lognormal(11, 1, n_samples),
            'average_deal_size': np.random.lognormal(10, 1, n_samples),
            'deals_won': np.random.poisson(5, n_samples),
            'support_tickets': np.random.poisson(8, n_samples),
            'nps_score': np.random.randint(-100, 100, n_samples),
            'days_since_last_purchase': np.random.randint(0, 180, n_samples),
            'product_usage_score': np.random.uniform(0, 100, n_samples),
            'engagement_score': np.random.uniform(0, 100, n_samples),
            'contract_value': np.random.lognormal(10, 1, n_samples),
            'monthly_revenue': np.random.uniform(1000, 10000, n_samples),
            'deals_per_month': np.random.uniform(0, 2, n_samples),
            'tickets_per_month': np.random.uniform(0, 5, n_samples),
            'health_score': np.random.uniform(0, 100, n_samples),
            'recency_score': np.random.uniform(0, 100, n_samples),
            'days_to_contract_end': np.random.randint(-30, 365, n_samples),
            'contract_urgency': np.random.uniform(0, 100, n_samples)
        }

        df = pd.DataFrame(data)

        # Generate target variable (churned) based on features
        churn_prob = (
            0.25 * (1 - df['health_score'] / 100) +
            0.20 * (1 - df['recency_score'] / 100) +
            0.15 * (df['tickets_per_month'] / 5) +
            0.15 * (1 - df['engagement_score'] / 100) +
            0.10 * (df['days_since_last_purchase'] / 180) +
            0.10 * ((df['nps_score'] < 0).astype(int)) +
            0.05 * (df['contract_urgency'] / 100)
        )

        df['churned'] = (churn_prob + np.random.normal(0, 0.1, n_samples) > 0.5).astype(int)

        return df

    def predict_churn(self, request: ChurnPredictionRequest) -> ChurnPredictionResponse:
        """
        Predict customer churn.

        Args:
            request: Churn prediction request

        Returns:
            Churn prediction response
        """
        try:
            # Engineer features
            customer_data = request.dict()
            features = self.feature_engineer.engineer_features(customer_data)

            # Extract model features
            X = self.feature_engineer.extract_model_features(features)

            # Scale features
            X_scaled = self.scaler.transform(X)

            # Predict
            churn_probability = self.model.predict_proba(X_scaled)[0, 1]

            # Determine risk level
            risk_level = self._determine_risk_level(churn_probability)

            # Identify key risk factors
            key_risk_factors = self._identify_risk_factors(features)

            # Generate recommendations
            recommended_actions = self._generate_retention_strategies(
                churn_probability,
                features,
                key_risk_factors
            )

            # Estimate lifetime value
            estimated_ltv = self._estimate_ltv(features)

            # Predict churn date
            predicted_churn_date = self._predict_churn_date(churn_probability, features)

            # Model confidence
            confidence = abs(churn_probability - 0.5) * 2

            return ChurnPredictionResponse(
                customer_id=request.customer_id,
                churn_probability=round(churn_probability, 4),
                risk_level=risk_level,
                key_risk_factors=key_risk_factors,
                recommended_actions=recommended_actions,
                estimated_ltv=round(estimated_ltv, 2),
                predicted_churn_date=predicted_churn_date,
                confidence=round(confidence, 4),
                predicted_at=datetime.utcnow()
            )

        except Exception as e:
            logger.error(f"Churn prediction error: {e}")
            raise

    def _determine_risk_level(self, churn_probability: float) -> ChurnRisk:
        """Determine churn risk level from probability."""
        if churn_probability >= 0.75:
            return ChurnRisk.CRITICAL
        elif churn_probability >= 0.50:
            return ChurnRisk.HIGH
        elif churn_probability >= 0.30:
            return ChurnRisk.MEDIUM
        else:
            return ChurnRisk.LOW

    def _identify_risk_factors(self, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify key risk factors."""
        risk_factors = []

        # Health score
        health_score = features.get('health_score', 50)
        if health_score < 40:
            risk_factors.append({
                'factor': 'Low Health Score',
                'value': health_score,
                'severity': 'high',
                'description': 'Product usage and engagement are critically low'
            })
        elif health_score < 60:
            risk_factors.append({
                'factor': 'Declining Health Score',
                'value': health_score,
                'severity': 'medium',
                'description': 'Product usage and engagement need improvement'
            })

        # Recency
        days_since_purchase = features.get('days_since_last_purchase', 0)
        if days_since_purchase > 90:
            risk_factors.append({
                'factor': 'Low Purchase Recency',
                'value': days_since_purchase,
                'severity': 'high',
                'description': f'No purchases in {days_since_purchase} days'
            })

        # Support tickets
        tickets_per_month = features.get('tickets_per_month', 0)
        if tickets_per_month > 3:
            risk_factors.append({
                'factor': 'High Support Ticket Volume',
                'value': tickets_per_month,
                'severity': 'high',
                'description': 'Frequent support issues indicate dissatisfaction'
            })

        # NPS
        nps_score = features.get('nps_score')
        if nps_score is not None and nps_score < 0:
            risk_factors.append({
                'factor': 'Detractor NPS Score',
                'value': nps_score,
                'severity': 'high',
                'description': 'Customer is a detractor and may churn soon'
            })

        # Contract urgency
        days_to_end = features.get('days_to_contract_end', 365)
        if 0 < days_to_end < 60:
            risk_factors.append({
                'factor': 'Contract Renewal Approaching',
                'value': days_to_end,
                'severity': 'high',
                'description': f'Contract ends in {days_to_end} days'
            })

        # Sort by severity
        severity_order = {'high': 0, 'medium': 1, 'low': 2}
        risk_factors.sort(key=lambda x: severity_order.get(x['severity'], 2))

        return risk_factors[:5]

    def _generate_retention_strategies(
        self,
        churn_probability: float,
        features: Dict[str, Any],
        risk_factors: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate retention strategies."""
        strategies = []

        if churn_probability >= 0.75:
            strategies.append("URGENT: Schedule executive-level intervention call within 24 hours")
            strategies.append("Offer premium support package or dedicated success manager")

        if features.get('health_score', 50) < 50:
            strategies.append("Launch product adoption program with hands-on training")
            strategies.append("Schedule quarterly business review to discuss usage and ROI")

        if features.get('nps_score', 0) < 0:
            strategies.append("Conduct satisfaction survey and address specific pain points")
            strategies.append("Assign relationship manager to improve customer experience")

        if features.get('days_since_last_purchase', 0) > 60:
            strategies.append("Offer limited-time upgrade promotion or renewal incentive")
            strategies.append("Present new features and product roadmap")

        if features.get('tickets_per_month', 0) > 2:
            strategies.append("Prioritize resolution of outstanding support tickets")
            strategies.append("Provide proactive technical account management")

        days_to_end = features.get('days_to_contract_end', 365)
        if 0 < days_to_end < 90:
            strategies.append(f"Initiate renewal discussion (contract ends in {days_to_end} days)")
            strategies.append("Prepare customized renewal proposal with value demonstration")

        if not strategies:
            strategies.append("Continue regular engagement and monitor health metrics")
            strategies.append("Share success stories and best practices")

        return strategies[:6]

    def _estimate_ltv(self, features: Dict[str, Any]) -> float:
        """Estimate customer lifetime value."""
        monthly_revenue = features.get('monthly_revenue', 0)
        months_as_customer = features.get('months_as_customer', 0)

        # Project future months based on churn risk
        health_score = features.get('health_score', 50)
        projected_months = max(12, 36 * (health_score / 100))

        # Calculate LTV
        ltv = monthly_revenue * projected_months

        return max(ltv, features.get('contract_value', 0))

    def _predict_churn_date(self, churn_probability: float, features: Dict[str, Any]) -> Optional[str]:
        """Predict when customer might churn."""
        if churn_probability < 0.30:
            return None

        # Estimate days to churn based on probability and contract
        days_to_contract_end = features.get('days_to_contract_end', 180)

        if churn_probability >= 0.75:
            days_to_churn = min(30, days_to_contract_end)
        elif churn_probability >= 0.50:
            days_to_churn = min(90, days_to_contract_end)
        else:
            days_to_churn = min(180, days_to_contract_end)

        churn_date = datetime.utcnow() + timedelta(days=days_to_churn)
        return churn_date.strftime("%Y-%m-%d")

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
        test_data = self._generate_synthetic_training_data(500)
        X = test_data.drop(['churned', 'customer_id'], axis=1, errors='ignore')
        y = test_data['churned']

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
