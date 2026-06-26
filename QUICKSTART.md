# Quick Start Guide

Get up and running with Sales Intelligence Agent in 5 minutes.

## Prerequisites

- Python 3.11+
- Docker & Docker Compose (recommended)

## Option 1: Docker (Recommended)

### 1. Clone and Configure

```bash
git clone https://github.com/yourusername/sales-intelligence-agent.git
cd sales-intelligence-agent
cp .env.example .env
```

### 2. Start Services

```bash
docker-compose up -d
```

### 3. Verify Installation

```bash
curl http://localhost:8000/health
```

### 4. View API Documentation

Open http://localhost:8000/docs in your browser

## Option 2: Local Installation

### 1. Clone and Setup

```bash
git clone https://github.com/yourusername/sales-intelligence-agent.git
cd sales-intelligence-agent
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Start Database Services

```bash
# PostgreSQL
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=salesagent123 postgres:15-alpine

# Redis
docker run -d -p 6379:6379 redis:7-alpine
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env with your database credentials
```

### 5. Run Application

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

## Quick API Examples

### Score a Lead

```python
import requests

response = requests.post("http://localhost:8000/score-lead", json={
    "company_name": "Acme Corp",
    "industry": "technology",
    "company_size": 500,
    "annual_revenue": 10000000.0,
    "website_visits": 15,
    "email_opens": 8,
    "email_clicks": 3,
    "content_downloads": 2,
    "demo_requested": True,
    "contact_name": "John Doe",
    "contact_email": "john@acme.com",
    "contact_title": "VP of Engineering",
    "lead_source": "webinar",
    "days_since_first_contact": 7
})

print(f"Lead Score: {response.json()['score']}")
```

### Forecast Pipeline

```python
response = requests.post("http://localhost:8000/forecast-pipeline", json={
    "forecast_months": 6,
    "include_confidence_intervals": True
})

print(f"Total Revenue: ${response.json()['total_predicted_revenue']:,.2f}")
```

### Predict Churn

```python
response = requests.post("http://localhost:8000/predict-churn", json={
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
})

result = response.json()
print(f"Churn Risk: {result['risk_level']} ({result['churn_probability']:.1%})")
```

## Next Steps

1. Read the full [README.md](README.md)
2. Explore [API Documentation](docs/API.md)
3. Learn about [ML Models](docs/ML_MODELS.md)
4. Run [examples](examples/example_usage.py)
5. Integrate with your CRM

## Common Commands

```bash
# Run tests
pytest

# View logs
docker-compose logs -f api

# Stop services
docker-compose down

# Restart services
docker-compose restart
```

## Troubleshooting

**Port already in use:**
```bash
# Change port in docker-compose.yml or .env
PORT=8001
```

**Database connection failed:**
```bash
# Check PostgreSQL is running
docker ps | grep postgres
```

**Redis connection failed:**
```bash
# Check Redis is running
docker ps | grep redis
```

## Support

- Documentation: [README.md](README.md)
- Issues: https://github.com/yourusername/sales-intelligence-agent/issues
- Email: support@salesintelligence.ai
