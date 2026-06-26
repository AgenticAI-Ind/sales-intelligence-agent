"""
Example usage of the Sales Intelligence Agent API.

This script demonstrates how to use all major API endpoints with practical examples.
"""

import requests
import json
from datetime import datetime
from typing import Dict, Any


# Configuration
API_BASE_URL = "http://localhost:8000"
API_KEY = "your_api_key_here"  # Optional, if authentication is enabled


def make_request(method: str, endpoint: str, data: Dict = None) -> Dict[str, Any]:
    """
    Make HTTP request to API.

    Args:
        method: HTTP method (GET, POST, etc.)
        endpoint: API endpoint
        data: Request payload

    Returns:
        API response as dictionary
    """
    url = f"{API_BASE_URL}{endpoint}"
    headers = {
        "Content-Type": "application/json",
        # "X-API-Key": API_KEY  # Uncomment if using API key auth
    }

    try:
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers)
        else:
            raise ValueError(f"Unsupported method: {method}")

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        if hasattr(e.response, 'text'):
            print(f"Error details: {e.response.text}")
        raise


def example_health_check():
    """Example: Check system health."""
    print("\n" + "=" * 60)
    print("EXAMPLE 1: Health Check")
    print("=" * 60)

    result = make_request("GET", "/health")

    print(f"\nSystem Status: {result['status'].upper()}")
    print(f"\nDatabase:")
    print(f"  PostgreSQL: {'✓' if result['services']['database']['postgres'] else '✗'}")
    print(f"  Redis: {'✓' if result['services']['database']['redis'] else '✗'}")

    print(f"\nML Models:")
    for model, status in result['services']['ml_models'].items():
        print(f"  {model}: {'✓' if status else '✗'}")


def example_score_lead():
    """Example: Score a lead."""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Score a Lead")
    print("=" * 60)

    lead_data = {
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

    print("\nLead Information:")
    print(f"  Company: {lead_data['company_name']}")
    print(f"  Contact: {lead_data['contact_name']} ({lead_data['contact_title']})")
    print(f"  Industry: {lead_data['industry'].title()}")
    print(f"  Size: {lead_data['company_size']} employees")
    print(f"  Revenue: ${lead_data['annual_revenue']:,.0f}")

    result = make_request("POST", "/score-lead", lead_data)

    print("\n" + "-" * 60)
    print("SCORING RESULTS:")
    print("-" * 60)
    print(f"\n🎯 Lead Score: {result['score']:.1f}/100")
    print(f"📊 Grade: {result['grade']}")
    print(f"💰 Probability to Close: {result['probability_to_close']:.1%}")
    print(f"💵 Estimated Deal Value: ${result['estimated_deal_value']:,.2f}")
    print(f"📅 Expected Close Date: {result.get('expected_close_date', 'N/A')}")
    print(f"🎲 Model Confidence: {result['confidence']:.1%}")

    print(f"\n✅ Recommended Action:")
    print(f"   {result['recommended_action']}")

    print(f"\n📈 Key Factors:")
    for factor in result['key_factors'][:3]:
        print(f"   • {factor['factor']}: {factor['value']} ({factor['impact']} impact)")


def example_forecast_pipeline():
    """Example: Forecast pipeline revenue."""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Pipeline Revenue Forecast")
    print("=" * 60)

    forecast_request = {
        "forecast_months": 6,
        "include_confidence_intervals": True
    }

    print(f"\nGenerating {forecast_request['forecast_months']}-month forecast...")

    result = make_request("POST", "/forecast-pipeline", forecast_request)

    print("\n" + "-" * 60)
    print("FORECAST RESULTS:")
    print("-" * 60)
    print(f"\n💰 Total Predicted Revenue: ${result['total_predicted_revenue']:,.2f}")
    print(f"📊 Confidence Level: {result['confidence_level']:.1%}")

    print(f"\n📅 Monthly Breakdown:")
    print(f"{'Month':<12} {'Revenue':>15} {'Lower Bound':>15} {'Upper Bound':>15}")
    print("-" * 60)
    for month_data in result['forecast']:
        month = month_data['month']
        revenue = month_data['predicted_revenue']
        lower = month_data.get('confidence_lower', 0)
        upper = month_data.get('confidence_upper', 0)
        print(f"{month:<12} ${revenue:>13,.0f} ${lower:>13,.0f} ${upper:>13,.0f}")

    print(f"\n📈 Trends:")
    trends = result['trends']
    print(f"   Direction: {trends['direction'].upper()}")
    print(f"   Change: {trends['percentage_change']:+.1f}%")
    print(f"   Avg Monthly: ${trends['average_monthly_revenue']:,.0f}")
    print(f"   Peak Month: {trends['peak_month']}")

    print(f"\n💡 Recommendations:")
    for i, rec in enumerate(result['recommendations'][:3], 1):
        print(f"   {i}. {rec}")


def example_predict_churn():
    """Example: Predict customer churn."""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Customer Churn Prediction")
    print("=" * 60)

    customer_data = {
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

    print("\nCustomer Profile:")
    print(f"  ID: {customer_data['customer_id']}")
    print(f"  Tenure: {customer_data['months_as_customer']} months")
    print(f"  Total Revenue: ${customer_data['total_revenue']:,.0f}")
    print(f"  NPS Score: {customer_data['nps_score']}")
    print(f"  Usage Score: {customer_data['product_usage_score']:.0f}/100")
    print(f"  Days Since Purchase: {customer_data['days_since_last_purchase']}")

    result = make_request("POST", "/predict-churn", customer_data)

    print("\n" + "-" * 60)
    print("CHURN PREDICTION RESULTS:")
    print("-" * 60)

    risk_level = result['risk_level'].upper()
    risk_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}
    print(f"\n{risk_emoji.get(risk_level, '⚪')} Risk Level: {risk_level}")
    print(f"📊 Churn Probability: {result['churn_probability']:.1%}")
    print(f"💰 Estimated LTV: ${result['estimated_ltv']:,.2f}")
    print(f"📅 Predicted Churn Date: {result.get('predicted_churn_date', 'N/A')}")
    print(f"🎲 Prediction Confidence: {result['confidence']:.1%}")

    print(f"\n⚠️  Risk Factors:")
    for factor in result['key_risk_factors'][:3]:
        severity_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}
        emoji = severity_emoji.get(factor['severity'], "⚪")
        print(f"   {emoji} {factor['factor']}")
        print(f"      {factor['description']}")

    print(f"\n💡 Recommended Actions:")
    for i, action in enumerate(result['recommended_actions'][:3], 1):
        print(f"   {i}. {action}")


def example_enrich_lead():
    """Example: Enrich lead data."""
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Lead Data Enrichment")
    print("=" * 60)

    enrichment_request = {
        "email": "contact@acme.com",
        "domain": "acme.com"
    }

    print(f"\nEnriching data for:")
    print(f"  Email: {enrichment_request['email']}")
    print(f"  Domain: {enrichment_request['domain']}")

    result = make_request("POST", "/enrich-lead", enrichment_request)

    print("\n" + "-" * 60)
    print("ENRICHMENT RESULTS:")
    print("-" * 60)

    print(f"\n📊 Data Sources: {', '.join(result['data_sources'])}")
    print(f"🎯 Confidence Score: {result['confidence_score']:.1%}")

    enriched = result['enriched_data']

    if 'company' in enriched:
        company = enriched['company']
        print(f"\n🏢 Company Information:")
        print(f"   Name: {company.get('name', 'N/A')}")
        print(f"   Industry: {company.get('industry', 'N/A')}")
        print(f"   Employees: {company.get('employee_count', 'N/A')}")
        print(f"   Revenue: ${company.get('annual_revenue', 0):,.0f}")
        print(f"   Location: {company.get('location', 'N/A')}")
        if 'technologies' in company:
            print(f"   Technologies: {', '.join(company.get('technologies', []))}")

    if 'person' in enriched:
        person = enriched['person']
        print(f"\n👤 Contact Information:")
        print(f"   Name: {person.get('name', 'N/A')}")
        print(f"   Title: {person.get('title', 'N/A')}")
        print(f"   Seniority: {person.get('seniority', 'N/A')}")
        print(f"   Location: {person.get('location', 'N/A')}")


def example_dashboard_insights():
    """Example: Get dashboard insights."""
    print("\n" + "=" * 60)
    print("EXAMPLE 6: Sales Dashboard Insights")
    print("=" * 60)

    result = make_request("GET", "/insights/dashboard")

    overview = result['overview']
    print("\n📊 OVERVIEW:")
    print(f"   Total Leads: {overview['total_leads']:,}")
    print(f"   Qualified Leads: {overview['qualified_leads']:,}")
    print(f"   Active Deals: {overview['active_deals']:,}")
    print(f"   Pipeline Value: ${overview['total_pipeline_value']:,.0f}")
    print(f"   Avg Deal Size: ${overview['average_deal_size']:,.0f}")
    print(f"   Win Rate: {overview['win_rate']:.1%}")

    print("\n🌟 TOP LEADS:")
    for i, lead in enumerate(result['top_leads'][:3], 1):
        print(f"   {i}. {lead['company']}")
        print(f"      Score: {lead['score']} ({lead['grade']}) | "
              f"Value: ${lead['estimated_value']:,.0f} | "
              f"Close: {lead['expected_close']}")

    print("\n⚠️  CHURN ALERTS:")
    for i, alert in enumerate(result['churn_alerts'][:2], 1):
        print(f"   {i}. {alert['customer']}")
        print(f"      Risk: {alert['risk_level'].upper()} | "
              f"LTV: ${alert['ltv']:,.0f} | "
              f"Action: {alert['action']}")

    forecast = result['revenue_forecast']
    print("\n💰 REVENUE FORECAST:")
    print(f"   Next Month: ${forecast['next_month']:,.0f}")
    print(f"   Next Quarter: ${forecast['next_quarter']:,.0f}")
    print(f"   Next Year: ${forecast['next_year']:,.0f}")
    print(f"   Confidence: {forecast['confidence']:.1%}")

    print("\n💡 RECOMMENDATIONS:")
    for i, rec in enumerate(result['recommendations'][:3], 1):
        print(f"   {i}. {rec}")


def example_automate_outreach():
    """Example: Automate outreach campaign."""
    print("\n" + "=" * 60)
    print("EXAMPLE 7: Automated Outreach Campaign")
    print("=" * 60)

    outreach_request = {
        "lead_ids": ["LEAD-001", "LEAD-002", "LEAD-003"],
        "campaign_type": "product_demo",
        "personalization_level": "high"
    }

    print(f"\nCreating campaign:")
    print(f"  Type: {outreach_request['campaign_type']}")
    print(f"  Leads: {len(outreach_request['lead_ids'])}")
    print(f"  Personalization: {outreach_request['personalization_level']}")

    result = make_request("POST", "/automate-outreach", outreach_request)

    print("\n" + "-" * 60)
    print("CAMPAIGN CREATED:")
    print("-" * 60)
    print(f"\n✅ Campaign ID: {result['campaign_id']}")
    print(f"📧 Leads Processed: {result['leads_processed']}")
    print(f"📮 Emails Scheduled: {result['emails_scheduled']}")
    print(f"📅 Estimated Send Time: {result['estimated_send_time']}")

    print(f"\n🎯 Personalization Tokens:")
    for token, count in result['personalization_tokens'].items():
        print(f"   {token}: {count}")


def example_model_metrics():
    """Example: Get ML model metrics."""
    print("\n" + "=" * 60)
    print("EXAMPLE 8: ML Model Performance Metrics")
    print("=" * 60)

    result = make_request("GET", "/models/metrics")

    models = result['models']

    print("\n🤖 Lead Scoring Model:")
    if 'lead_scorer' in models:
        metrics = models['lead_scorer']
        print(f"   Accuracy: {metrics.get('accuracy', 0):.1%}")
        print(f"   Precision: {metrics.get('precision', 0):.1%}")
        print(f"   Recall: {metrics.get('recall', 0):.1%}")
        print(f"   F1 Score: {metrics.get('f1_score', 0):.1%}")
        print(f"   ROC-AUC: {metrics.get('roc_auc', 0):.1%}")

    print("\n📈 Pipeline Forecasting Model:")
    if 'pipeline_forecaster' in models:
        metrics = models['pipeline_forecaster']
        print(f"   MAE: ${metrics.get('mae', 0):,.2f}")
        print(f"   RMSE: ${metrics.get('rmse', 0):,.2f}")
        print(f"   R² Score: {metrics.get('r2', 0):.3f}")
        print(f"   MAPE: {metrics.get('mape', 0):.1f}%")

    print("\n⚠️  Churn Prediction Model:")
    if 'churn_predictor' in models:
        metrics = models['churn_predictor']
        print(f"   Accuracy: {metrics.get('accuracy', 0):.1%}")
        print(f"   Precision: {metrics.get('precision', 0):.1%}")
        print(f"   Recall: {metrics.get('recall', 0):.1%}")
        print(f"   F1 Score: {metrics.get('f1_score', 0):.1%}")
        print(f"   ROC-AUC: {metrics.get('roc_auc', 0):.1%}")


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print(" " * 15 + "SALES INTELLIGENCE AGENT")
    print(" " * 20 + "API Examples")
    print("=" * 60)

    try:
        # Run all examples
        example_health_check()
        example_score_lead()
        example_forecast_pipeline()
        example_predict_churn()
        example_enrich_lead()
        example_dashboard_insights()
        example_automate_outreach()
        example_model_metrics()

        print("\n" + "=" * 60)
        print("✅ All examples completed successfully!")
        print("=" * 60 + "\n")

    except Exception as e:
        print(f"\n❌ Error running examples: {e}")
        raise


if __name__ == "__main__":
    main()
