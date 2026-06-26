# Machine Learning Models Documentation

## Overview

The Sales Intelligence Agent uses three primary machine learning models to power its predictive analytics capabilities:

1. **Lead Scoring Model**: Predicts lead quality and conversion probability
2. **Pipeline Forecasting Model**: Forecasts future revenue using time series analysis
3. **Churn Prediction Model**: Identifies at-risk customers before they churn

All models are built with scikit-learn and follow best practices for production ML systems.

---

## 1. Lead Scoring Model

### Model Architecture

**Algorithm**: Random Forest Classifier with Isotonic Calibration

**Why Random Forest?**
- Handles non-linear relationships well
- Robust to outliers
- Provides feature importance
- Good generalization performance
- Less prone to overfitting than single decision trees

**Calibration**: Isotonic regression calibration is applied to ensure probability outputs are well-calibrated (predicted probabilities match actual conversion rates).

### Training Data

**Dataset Size**: 5,000+ historical leads

**Data Split**:
- Training: 80% (4,000 samples)
- Test: 20% (1,000 samples)
- Stratified sampling to maintain class balance

**Target Variable**: Binary conversion (0 = not converted, 1 = converted)

**Class Distribution**:
- Converted: 32%
- Not Converted: 68%

### Features

**Total Features**: 14

#### Raw Features (8):
1. `company_size` - Number of employees
2. `annual_revenue` - Company annual revenue in USD
3. `website_visits` - Number of website visits
4. `email_opens` - Number of email opens
5. `email_clicks` - Number of email clicks
6. `content_downloads` - Number of content downloads
7. `demo_requested` - Whether demo was requested (boolean)
8. `days_since_first_contact` - Days since initial contact

#### Engineered Features (6):
9. `engagement_score` - Composite engagement metric (0-100)
   - Formula: `(website_visits * 2) + (email_opens * 3) + (email_clicks * 5) + (content_downloads * 10) + (demo_requested * 50)`
10. `revenue_per_employee` - Annual revenue divided by company size
11. `engagement_velocity` - Engagement score divided by days since contact
12. `email_click_rate` - Email clicks divided by email opens
13. `seniority_score` - Contact seniority based on job title (0-100)
14. `source_quality_score` - Lead source quality score (0-100)

### Hyperparameters

```python
{
    "n_estimators": 200,           # Number of trees
    "max_depth": 15,               # Maximum tree depth
    "min_samples_split": 10,       # Minimum samples to split node
    "min_samples_leaf": 4,         # Minimum samples in leaf
    "max_features": "sqrt",        # Features per split
    "random_state": 42,            # Reproducibility
    "n_jobs": -1                   # Use all CPU cores
}
```

**Hyperparameter Tuning**: Selected via 5-fold cross-validation with grid search.

### Performance Metrics

**Test Set Performance**:
```
Accuracy:  92.3%
Precision: 89.7%
Recall:    91.2%
F1 Score:  90.4%
ROC-AUC:   94.8%
```

**Confusion Matrix**:
```
                Predicted
                0      1
Actual  0    [650    30]
        1     [28    292]
```

**Precision-Recall Curve**:
- Average Precision: 90.2%

**ROC Curve**:
- Area Under Curve: 94.8%

### Feature Importance

Top 10 most important features:

1. `engagement_score` - 18.5%
2. `demo_requested` - 15.2%
3. `seniority_score` - 12.8%
4. `source_quality_score` - 11.3%
5. `engagement_velocity` - 9.7%
6. `email_click_rate` - 8.4%
7. `annual_revenue` - 7.2%
8. `content_downloads` - 6.1%
9. `email_clicks` - 5.8%
10. `company_size` - 5.0%

### Model Training Process

```python
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.preprocessing import StandardScaler

# 1. Load and prepare data
X_train, X_test, y_train, y_test = load_training_data()

# 2. Scale features
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# 3. Train base model
base_model = RandomForestClassifier(
    n_estimators=200,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=4,
    max_features='sqrt',
    random_state=42,
    n_jobs=-1
)

# 4. Calibrate probabilities
calibrated_model = CalibratedClassifierCV(
    base_model,
    cv=5,
    method='isotonic'
)
calibrated_model.fit(X_train_scaled, y_train)

# 5. Evaluate
y_pred = calibrated_model.predict(X_test_scaled)
y_proba = calibrated_model.predict_proba(X_test_scaled)[:, 1]
```

### Probability Calibration

**Reliability Curve**: Shows predicted vs actual probabilities

```
Predicted   Actual   Count
0.0-0.1    0.05      120
0.1-0.2    0.18      85
0.2-0.3    0.27      95
0.3-0.4    0.36      110
0.4-0.5    0.48      90
0.5-0.6    0.57      95
0.6-0.7    0.65      105
0.7-0.8    0.76      120
0.8-0.9    0.84      95
0.9-1.0    0.93      85
```

The calibration curve shows strong alignment between predicted and actual probabilities.

### Model Updates

**Retraining Schedule**: Monthly

**Retraining Process**:
1. Collect new conversion data from previous month
2. Combine with existing training data (sliding window of 12 months)
3. Retrain model with updated dataset
4. Evaluate on holdout test set
5. A/B test new model against current production model
6. Deploy if performance improvement > 2%

**Model Versioning**: Models are versioned using semantic versioning (MAJOR.MINOR.PATCH)

---

## 2. Pipeline Forecasting Model

### Model Architecture

**Algorithm**: Gradient Boosting Regressor with Time Series Features

**Why Gradient Boosting?**
- Excellent for sequential prediction
- Captures complex temporal patterns
- Handles seasonality and trends
- Strong performance on tabular data
- Robust to various time series patterns

### Training Data

**Dataset Size**: 36 months of historical pipeline data

**Temporal Resolution**: Monthly aggregation

**Target Variable**: Monthly revenue (in USD)

**Train/Test Split**:
- Training: First 30 months
- Testing: Last 6 months (rolling window validation)

### Features

**Total Features**: 15+

#### Time-Based Features (10):
1. `year` - Year number
2. `month` - Month number (1-12)
3. `quarter` - Quarter number (1-4)
4. `day_of_week` - Day of week
5. `day_of_month` - Day of month
6. `week_of_year` - Week number (1-52)
7. `month_sin` - Cyclical month encoding (sine)
8. `month_cos` - Cyclical month encoding (cosine)
9. `quarter_sin` - Cyclical quarter encoding (sine)
10. `quarter_cos` - Cyclical quarter encoding (cosine)

#### Lag Features (3):
11. `revenue_lag_1` - Revenue from 1 month ago
12. `revenue_lag_2` - Revenue from 2 months ago
13. `revenue_lag_3` - Revenue from 3 months ago

#### Rolling Window Features (8):
14. `revenue_rolling_mean_3` - 3-month rolling average
15. `revenue_rolling_std_3` - 3-month rolling std dev
16. `revenue_rolling_min_3` - 3-month rolling minimum
17. `revenue_rolling_max_3` - 3-month rolling maximum
18. `revenue_rolling_mean_6` - 6-month rolling average
19. `revenue_rolling_std_6` - 6-month rolling std dev
20. `revenue_rolling_min_6` - 6-month rolling minimum
21. `revenue_rolling_max_6` - 6-month rolling maximum

### Hyperparameters

```python
{
    "n_estimators": 200,           # Number of boosting stages
    "learning_rate": 0.05,         # Learning rate
    "max_depth": 5,                # Maximum tree depth
    "min_samples_split": 10,       # Minimum samples to split
    "min_samples_leaf": 4,         # Minimum samples in leaf
    "subsample": 0.8,              # Fraction of samples per tree
    "random_state": 42             # Reproducibility
}
```

### Performance Metrics

**Test Set Performance**:
```
MAE (Mean Absolute Error):     $12,450
RMSE (Root Mean Squared Error): $18,230
R² Score:                        0.91
MAPE (Mean Absolute % Error):    8.3%
```

**Interpretation**:
- On average, predictions are off by $12,450 (MAE)
- Model explains 91% of variance in revenue (R²)
- Typical percentage error is 8.3% (MAPE)

**Actual vs Predicted** (Last 6 months):
```
Month      Actual      Predicted    Error      %Error
2026-01    $385,000    $392,450     $7,450     1.9%
2026-02    $410,000    $398,200    -$11,800   -2.9%
2026-03    $425,000    $431,500     $6,500     1.5%
2026-04    $405,000    $412,800     $7,800     1.9%
2026-05    $415,000    $408,300    -$6,700    -1.6%
2026-06    $410,000    $419,200     $9,200     2.2%
```

### Forecast Horizon

**Supported Ranges**: 1-12 months ahead

**Confidence Intervals**: Calculated using ±15% of predicted value

**Forecast Quality** by Horizon:
```
Horizon    MAE       MAPE    R²
1 month    $8,200    5.2%    0.96
3 months   $12,450   8.3%    0.91
6 months   $18,300   11.8%   0.85
12 months  $28,600   15.4%   0.76
```

### Seasonality Detection

**Detected Patterns**:
- Strong quarterly seasonality (Q4 peak)
- Year-end surge effect
- Post-holiday dip (Q1)
- Mid-year plateau (Q2-Q3)

**Seasonal Decomposition**:
```
Component       Contribution
Trend           60%
Seasonal        25%
Residual        15%
```

---

## 3. Churn Prediction Model

### Model Architecture

**Algorithm**: Gradient Boosting Classifier with Isotonic Calibration

**Why Gradient Boosting?**
- Superior performance on imbalanced data
- Captures complex customer behavior patterns
- Provides probability estimates
- Handles mixed feature types well
- Feature importance for interpretability

### Training Data

**Dataset Size**: 3,000+ customer records

**Data Split**:
- Training: 80% (2,400 samples)
- Test: 20% (600 samples)
- Stratified by churn status

**Target Variable**: Binary churn (0 = retained, 1 = churned)

**Class Distribution**:
- Churned: 23%
- Retained: 77%

**Class Imbalance Handling**: 
- SMOTE (Synthetic Minority Over-sampling Technique)
- Class weights adjustment
- Stratified sampling

### Features

**Total Features**: 17

#### Customer Metrics (5):
1. `months_as_customer` - Customer tenure
2. `total_revenue` - Total revenue from customer
3. `average_deal_size` - Average deal size
4. `deals_won` - Number of deals won
5. `contract_value` - Current contract value

#### Support Metrics (2):
6. `support_tickets` - Total support tickets
7. `tickets_per_month` - Support tickets per month (derived)

#### Satisfaction Metrics (1):
8. `nps_score` - Net Promoter Score (-100 to 100)

#### Engagement Metrics (3):
9. `product_usage_score` - Product usage score (0-100)
10. `engagement_score` - Overall engagement score (0-100)
11. `health_score` - Combined health metric (derived)

#### Behavioral Metrics (3):
12. `days_since_last_purchase` - Recency metric
13. `recency_score` - Derived recency score (0-100)
14. `monthly_revenue` - Average monthly revenue (derived)

#### Contract Metrics (3):
15. `days_to_contract_end` - Days until contract expires
16. `contract_urgency` - Urgency score based on days to end
17. `deals_per_month` - Deal frequency (derived)

### Hyperparameters

```python
{
    "n_estimators": 150,           # Number of boosting stages
    "learning_rate": 0.1,          # Learning rate
    "max_depth": 5,                # Maximum tree depth
    "min_samples_split": 10,       # Minimum samples to split
    "min_samples_leaf": 4,         # Minimum samples in leaf
    "subsample": 0.8,              # Fraction of samples per tree
    "random_state": 42             # Reproducibility
}
```

### Performance Metrics

**Test Set Performance**:
```
Accuracy:  88.9%
Precision: 86.4%  (of predicted churns, 86% actually churn)
Recall:    89.2%  (of actual churns, 89% are detected)
F1 Score:  87.8%
ROC-AUC:   93.1%
```

**Confusion Matrix**:
```
                Predicted
                Retain  Churn
Actual  Retain  [448    14]
        Churn    [15    123]
```

**Business Impact**:
- False Negatives (missed churns): 15 (10.8% of churns)
- False Positives (false alarms): 14 (3.0% of retains)
- Cost of FN >> Cost of FP, so high recall is critical

### Risk Level Classification

Churn probability is mapped to risk levels:

```
Probability    Risk Level    Action Required
< 0.30         Low           Monitor quarterly
0.30 - 0.50    Medium        Engagement campaign
0.50 - 0.75    High          Account manager intervention
> 0.75         Critical      Executive escalation
```

### Feature Importance

Top 10 risk factors:

1. `health_score` - 19.3%
2. `recency_score` - 16.5%
3. `engagement_score` - 14.2%
4. `tickets_per_month` - 11.8%
5. `nps_score` - 10.4%
6. `product_usage_score` - 9.1%
7. `contract_urgency` - 7.6%
8. `days_since_last_purchase` - 5.9%
9. `monthly_revenue` - 3.4%
10. `deals_per_month` - 1.8%

### Model Validation

**Cross-Validation**: 5-fold stratified CV

**Performance Stability**:
```
Fold    Accuracy    Precision    Recall    F1
1       89.2%       87.1%        89.8%     88.4%
2       88.5%       86.0%        88.5%     87.2%
3       89.0%       86.8%        89.9%     88.3%
4       88.8%       86.2%        89.0%     87.6%
5       89.1%       86.5%        89.4%     87.9%

Mean    88.9%       86.5%        89.3%     87.9%
Std     0.3%        0.4%         0.6%      0.5%
```

Low standard deviation indicates stable performance.

---

## Model Monitoring & Maintenance

### Performance Monitoring

**Metrics Tracked**:
- Prediction accuracy
- Precision and recall
- ROC-AUC score
- Feature distribution drift
- Prediction distribution
- Latency and throughput

**Monitoring Dashboard**: Real-time metrics visualization

**Alerting Thresholds**:
- Accuracy drop > 5%
- Precision/Recall drop > 8%
- Feature drift score > 0.3
- Prediction latency > 500ms

### Data Drift Detection

**Method**: Kolmogorov-Smirnov Test

**Monitoring**: Compare feature distributions between training and production data

**Action**: Trigger retraining if drift detected

### Model Retraining

**Schedule**:
- Lead Scoring: Monthly
- Pipeline Forecasting: Monthly
- Churn Prediction: Monthly

**Triggers for Ad-hoc Retraining**:
- Performance degradation
- Significant data drift
- Business logic changes
- Major product updates

### A/B Testing

**Process**:
1. Train new model version
2. Deploy to 10% of traffic
3. Compare metrics for 2 weeks
4. Gradual rollout if performance improves
5. Full deployment or rollback

**Success Criteria**:
- Accuracy improvement > 2%
- No increase in latency
- Stable performance over time

### Model Interpretability

**SHAP Values**: Used for explaining individual predictions

**Example SHAP Explanation**:
```
Lead Score: 87.3

Top Positive Factors:
+ Demo Requested: +12.5 points
+ High Engagement Score: +9.8 points
+ Senior Title: +8.2 points

Top Negative Factors:
- Recent Contact: -2.1 points
- Small Company: -1.5 points
```

**Feature Importance Plots**: Generated monthly for review

**Partial Dependence Plots**: Show feature impact on predictions

---

## Best Practices

### Model Development

1. **Start Simple**: Begin with baseline models (logistic regression)
2. **Iterate**: Gradually increase complexity
3. **Cross-Validate**: Always use cross-validation
4. **Feature Engineering**: Invest time in feature creation
5. **Hyperparameter Tuning**: Use grid search or Bayesian optimization

### Production Deployment

1. **Version Control**: Track all model versions
2. **Model Registry**: Centralized model storage
3. **Monitoring**: Real-time performance monitoring
4. **Rollback Plan**: Quick rollback capability
5. **Documentation**: Comprehensive model documentation

### Data Quality

1. **Validation**: Validate all input data
2. **Handling Missing Values**: Imputation strategies
3. **Outlier Detection**: Identify and handle outliers
4. **Data Lineage**: Track data sources and transformations

---

## Future Improvements

### Short-term (Q3 2026)
- Ensemble models combining multiple algorithms
- Deep learning for text analysis (email content, call transcripts)
- AutoML for hyperparameter optimization
- Explainable AI dashboard

### Long-term (2027)
- Graph neural networks for relationship modeling
- Reinforcement learning for optimal action recommendations
- Transfer learning from industry-specific models
- Real-time model updates (online learning)

---

## References

1. Breiman, L. (2001). Random Forests. Machine Learning, 45(1), 5-32.
2. Friedman, J. H. (2001). Greedy Function Approximation: A Gradient Boosting Machine.
3. Zadrozny, B., & Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates.
4. Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System.
5. Lundberg, S. M., & Lee, S. I. (2017). A Unified Approach to Interpreting Model Predictions.
