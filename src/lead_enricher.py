"""
Lead enrichment module for data augmentation from external sources.

This module integrates with various data providers like Clearbit, Hunter.io,
and other enrichment APIs to augment lead data with company information,
contact details, and social profiles.
"""

import os
import logging
from typing import Dict, List, Any, Optional
import requests
from datetime import datetime
import re

from src.models import LeadEnrichmentRequest, LeadEnrichmentResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EnrichmentError(Exception):
    """Custom exception for enrichment errors."""
    pass


class ClearbitEnricher:
    """Clearbit API integration for company and person enrichment."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Clearbit enricher.

        Args:
            api_key: Clearbit API key
        """
        self.api_key = api_key or os.getenv("CLEARBIT_API_KEY")
        self.base_url = "https://person-stream.clearbit.com/v2"
        self.company_url = "https://company-stream.clearbit.com/v2"

    def enrich_person(self, email: str) -> Dict[str, Any]:
        """
        Enrich person data by email.

        Args:
            email: Email address

        Returns:
            Enriched person data
        """
        try:
            url = f"{self.base_url}/people/find"
            params = {"email": email}

            response = requests.get(
                url,
                params=params,
                auth=(self.api_key, ""),
                timeout=10
            )

            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                logger.warning(f"No Clearbit data found for email: {email}")
                return {}
            else:
                logger.error(f"Clearbit API error: {response.status_code}")
                return {}

        except Exception as e:
            logger.error(f"Clearbit person enrichment error: {e}")
            return {}

    def enrich_company(self, domain: str) -> Dict[str, Any]:
        """
        Enrich company data by domain.

        Args:
            domain: Company domain

        Returns:
            Enriched company data
        """
        try:
            url = f"{self.company_url}/companies/find"
            params = {"domain": domain}

            response = requests.get(
                url,
                params=params,
                auth=(self.api_key, ""),
                timeout=10
            )

            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                logger.warning(f"No Clearbit data found for domain: {domain}")
                return {}
            else:
                logger.error(f"Clearbit API error: {response.status_code}")
                return {}

        except Exception as e:
            logger.error(f"Clearbit company enrichment error: {e}")
            return {}


class HunterEnricher:
    """Hunter.io API integration for email finding and verification."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Hunter enricher.

        Args:
            api_key: Hunter.io API key
        """
        self.api_key = api_key or os.getenv("HUNTER_API_KEY")
        self.base_url = "https://api.hunter.io/v2"

    def find_email(self, domain: str, first_name: str, last_name: str) -> Dict[str, Any]:
        """
        Find email address for a person.

        Args:
            domain: Company domain
            first_name: Person's first name
            last_name: Person's last name

        Returns:
            Email finding results
        """
        try:
            url = f"{self.base_url}/email-finder"
            params = {
                "domain": domain,
                "first_name": first_name,
                "last_name": last_name,
                "api_key": self.api_key
            }

            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Hunter API error: {response.status_code}")
                return {}

        except Exception as e:
            logger.error(f"Hunter email finding error: {e}")
            return {}

    def verify_email(self, email: str) -> Dict[str, Any]:
        """
        Verify email address.

        Args:
            email: Email address to verify

        Returns:
            Verification results
        """
        try:
            url = f"{self.base_url}/email-verifier"
            params = {
                "email": email,
                "api_key": self.api_key
            }

            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Hunter API error: {response.status_code}")
                return {}

        except Exception as e:
            logger.error(f"Hunter email verification error: {e}")
            return {}

    def get_domain_info(self, domain: str) -> Dict[str, Any]:
        """
        Get domain information.

        Args:
            domain: Company domain

        Returns:
            Domain information
        """
        try:
            url = f"{self.base_url}/domain-search"
            params = {
                "domain": domain,
                "api_key": self.api_key
            }

            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Hunter API error: {response.status_code}")
                return {}

        except Exception as e:
            logger.error(f"Hunter domain search error: {e}")
            return {}


class MockEnricher:
    """Mock enricher for testing and demo purposes."""

    def enrich_by_email(self, email: str) -> Dict[str, Any]:
        """
        Mock enrichment by email.

        Args:
            email: Email address

        Returns:
            Mock enriched data
        """
        domain = email.split('@')[1] if '@' in email else 'example.com'

        return {
            "person": {
                "name": "John Doe",
                "title": "VP of Engineering",
                "seniority": "executive",
                "location": "San Francisco, CA",
                "linkedin": f"https://linkedin.com/in/{email.split('@')[0]}",
                "twitter": f"https://twitter.com/{email.split('@')[0]}"
            },
            "company": {
                "name": domain.split('.')[0].title(),
                "domain": domain,
                "industry": "Technology",
                "employee_count": 500,
                "annual_revenue": 50000000,
                "founded": 2015,
                "location": "San Francisco, CA",
                "description": "Leading technology company",
                "technologies": ["Python", "AWS", "React"],
                "social_profiles": {
                    "linkedin": f"https://linkedin.com/company/{domain.split('.')[0]}",
                    "twitter": f"https://twitter.com/{domain.split('.')[0]}"
                }
            }
        }

    def enrich_by_domain(self, domain: str) -> Dict[str, Any]:
        """
        Mock enrichment by domain.

        Args:
            domain: Company domain

        Returns:
            Mock enriched data
        """
        return {
            "company": {
                "name": domain.split('.')[0].title(),
                "domain": domain,
                "industry": "Technology",
                "employee_count": 500,
                "annual_revenue": 50000000,
                "founded": 2015,
                "location": "San Francisco, CA",
                "description": "Leading technology company",
                "technologies": ["Python", "AWS", "React"],
                "funding_raised": 10000000,
                "funding_stage": "Series B"
            }
        }


class LeadEnricher:
    """Main lead enrichment orchestrator."""

    def __init__(
        self,
        clearbit_api_key: Optional[str] = None,
        hunter_api_key: Optional[str] = None,
        use_mock: bool = False
    ):
        """
        Initialize lead enricher.

        Args:
            clearbit_api_key: Clearbit API key
            hunter_api_key: Hunter.io API key
            use_mock: Use mock enricher for testing
        """
        self.use_mock = use_mock or not (clearbit_api_key or hunter_api_key)

        if self.use_mock:
            logger.info("Using mock enricher")
            self.mock_enricher = MockEnricher()
        else:
            self.clearbit = ClearbitEnricher(clearbit_api_key)
            self.hunter = HunterEnricher(hunter_api_key)

    def enrich_lead(self, request: LeadEnrichmentRequest) -> LeadEnrichmentResponse:
        """
        Enrich lead data from multiple sources.

        Args:
            request: Enrichment request

        Returns:
            Enriched lead data
        """
        try:
            enriched_data = {}
            data_sources = []
            confidence_scores = []

            # Enrich by email
            if request.email:
                email_data = self._enrich_by_email(request.email)
                if email_data:
                    enriched_data.update(email_data)
                    data_sources.append("email_enrichment")
                    confidence_scores.append(0.85)

            # Enrich by domain
            if request.domain:
                domain_data = self._enrich_by_domain(request.domain)
                if domain_data:
                    enriched_data.update(domain_data)
                    data_sources.append("domain_enrichment")
                    confidence_scores.append(0.80)

            # Enrich by company name
            if request.company_name:
                company_data = self._enrich_by_company_name(request.company_name)
                if company_data:
                    enriched_data.update(company_data)
                    data_sources.append("company_search")
                    confidence_scores.append(0.75)

            # Calculate overall confidence
            confidence_score = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.5

            # Add metadata
            enriched_data["enrichment_metadata"] = {
                "sources_used": data_sources,
                "enrichment_date": datetime.utcnow().isoformat(),
                "fields_enriched": list(enriched_data.keys())
            }

            return LeadEnrichmentResponse(
                enriched_data=enriched_data,
                data_sources=data_sources,
                confidence_score=confidence_score,
                enriched_at=datetime.utcnow()
            )

        except Exception as e:
            logger.error(f"Lead enrichment error: {e}")
            raise EnrichmentError(f"Enrichment failed: {e}")

    def _enrich_by_email(self, email: str) -> Dict[str, Any]:
        """
        Enrich data by email address.

        Args:
            email: Email address

        Returns:
            Enriched data
        """
        if self.use_mock:
            return self.mock_enricher.enrich_by_email(email)

        enriched = {}

        # Try Clearbit
        clearbit_data = self.clearbit.enrich_person(email)
        if clearbit_data:
            enriched.update(self._parse_clearbit_person(clearbit_data))

        # Try Hunter for verification
        hunter_data = self.hunter.verify_email(email)
        if hunter_data:
            enriched.update(self._parse_hunter_verification(hunter_data))

        return enriched

    def _enrich_by_domain(self, domain: str) -> Dict[str, Any]:
        """
        Enrich data by company domain.

        Args:
            domain: Company domain

        Returns:
            Enriched data
        """
        if self.use_mock:
            return self.mock_enricher.enrich_by_domain(domain)

        enriched = {}

        # Try Clearbit
        clearbit_data = self.clearbit.enrich_company(domain)
        if clearbit_data:
            enriched.update(self._parse_clearbit_company(clearbit_data))

        # Try Hunter
        hunter_data = self.hunter.get_domain_info(domain)
        if hunter_data:
            enriched.update(self._parse_hunter_domain(hunter_data))

        return enriched

    def _enrich_by_company_name(self, company_name: str) -> Dict[str, Any]:
        """
        Enrich data by company name.

        Args:
            company_name: Company name

        Returns:
            Enriched data
        """
        # Try to find domain from company name
        domain = self._guess_domain_from_name(company_name)
        if domain:
            return self._enrich_by_domain(domain)

        return {}

    def _parse_clearbit_person(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Clearbit person data."""
        return {
            "person": {
                "name": data.get("name", {}).get("fullName"),
                "title": data.get("employment", {}).get("title"),
                "seniority": data.get("employment", {}).get("seniority"),
                "location": data.get("geo", {}).get("city"),
                "linkedin": data.get("linkedin", {}).get("handle"),
                "twitter": data.get("twitter", {}).get("handle")
            }
        }

    def _parse_clearbit_company(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Clearbit company data."""
        return {
            "company": {
                "name": data.get("name"),
                "domain": data.get("domain"),
                "industry": data.get("category", {}).get("industry"),
                "employee_count": data.get("metrics", {}).get("employees"),
                "annual_revenue": data.get("metrics", {}).get("annualRevenue"),
                "founded": data.get("foundedYear"),
                "location": data.get("geo", {}).get("city"),
                "description": data.get("description"),
                "technologies": data.get("tech", [])
            }
        }

    def _parse_hunter_verification(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Hunter verification data."""
        return {
            "email_verification": {
                "status": data.get("data", {}).get("status"),
                "score": data.get("data", {}).get("score"),
                "result": data.get("data", {}).get("result")
            }
        }

    def _parse_hunter_domain(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Hunter domain data."""
        domain_data = data.get("data", {})
        return {
            "company": {
                "domain": domain_data.get("domain"),
                "organization": domain_data.get("organization"),
                "email_pattern": domain_data.get("pattern")
            }
        }

    def _guess_domain_from_name(self, company_name: str) -> Optional[str]:
        """
        Guess domain from company name.

        Args:
            company_name: Company name

        Returns:
            Guessed domain or None
        """
        # Simple heuristic: convert to lowercase, remove spaces, add .com
        clean_name = re.sub(r'[^a-z0-9]', '', company_name.lower())
        return f"{clean_name}.com"

    def batch_enrich(self, requests: List[LeadEnrichmentRequest]) -> List[LeadEnrichmentResponse]:
        """
        Enrich multiple leads in batch.

        Args:
            requests: List of enrichment requests

        Returns:
            List of enrichment responses
        """
        results = []

        for request in requests:
            try:
                result = self.enrich_lead(request)
                results.append(result)
            except Exception as e:
                logger.error(f"Batch enrichment error for {request}: {e}")
                # Add error result
                results.append(LeadEnrichmentResponse(
                    enriched_data={"error": str(e)},
                    data_sources=[],
                    confidence_score=0.0,
                    enriched_at=datetime.utcnow()
                ))

        return results

    def get_enrichment_stats(self) -> Dict[str, Any]:
        """
        Get enrichment statistics.

        Returns:
            Enrichment statistics
        """
        return {
            "mode": "mock" if self.use_mock else "live",
            "available_sources": ["clearbit", "hunter"] if not self.use_mock else ["mock"],
            "supported_enrichment_types": ["email", "domain", "company_name"]
        }
