"""
CRM integration module for Salesforce and HubSpot.

This module provides seamless integration with popular CRM platforms,
enabling data synchronization, lead management, and automated workflows.
"""

import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CRMIntegrationError(Exception):
    """Custom exception for CRM integration errors."""
    pass


class BaseCRMIntegrator:
    """Base class for CRM integrations."""

    def __init__(self):
        """Initialize base CRM integrator."""
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """
        Create requests session with retry logic.

        Returns:
            Configured requests session
        """
        session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "PUT", "DELETE", "OPTIONS", "TRACE", "POST"],
            backoff_factor=1
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """
        Handle API response.

        Args:
            response: API response

        Returns:
            Response data

        Raises:
            CRMIntegrationError: If request fails
        """
        try:
            response.raise_for_status()
            return response.json() if response.text else {}
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error: {e}")
            raise CRMIntegrationError(f"API request failed: {e}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error: {e}")
            raise CRMIntegrationError(f"Request failed: {e}")
        except ValueError as e:
            logger.error(f"JSON decode error: {e}")
            raise CRMIntegrationError(f"Invalid JSON response: {e}")


class SalesforceIntegrator(BaseCRMIntegrator):
    """Salesforce CRM integration."""

    def __init__(
        self,
        instance_url: Optional[str] = None,
        access_token: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None
    ):
        """
        Initialize Salesforce integrator.

        Args:
            instance_url: Salesforce instance URL
            access_token: OAuth access token
            client_id: OAuth client ID
            client_secret: OAuth client secret
        """
        super().__init__()

        self.instance_url = instance_url or os.getenv("SALESFORCE_INSTANCE_URL")
        self.access_token = access_token or os.getenv("SALESFORCE_ACCESS_TOKEN")
        self.client_id = client_id or os.getenv("SALESFORCE_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("SALESFORCE_CLIENT_SECRET")

        if not self.instance_url or not self.access_token:
            logger.warning("Salesforce credentials not configured")

        self.api_version = "v58.0"
        self.base_url = f"{self.instance_url}/services/data/{self.api_version}"

    def _get_headers(self) -> Dict[str, str]:
        """Get API request headers."""
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

    def create_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a lead in Salesforce.

        Args:
            lead_data: Lead data

        Returns:
            Created lead information
        """
        try:
            url = f"{self.base_url}/sobjects/Lead"

            # Map to Salesforce fields
            sf_data = {
                "FirstName": lead_data.get("contact_name", "").split()[0],
                "LastName": " ".join(lead_data.get("contact_name", "").split()[1:]) or "Unknown",
                "Email": lead_data.get("contact_email"),
                "Title": lead_data.get("contact_title"),
                "Company": lead_data.get("company_name"),
                "Industry": lead_data.get("industry", "").title(),
                "NumberOfEmployees": lead_data.get("company_size"),
                "AnnualRevenue": lead_data.get("annual_revenue"),
                "LeadSource": lead_data.get("lead_source", "").title(),
                "Status": "Open - Not Contacted"
            }

            response = self.session.post(
                url,
                json=sf_data,
                headers=self._get_headers(),
                timeout=30
            )

            result = self._handle_response(response)
            logger.info(f"Lead created in Salesforce: {result.get('id')}")

            return result

        except Exception as e:
            logger.error(f"Failed to create Salesforce lead: {e}")
            raise CRMIntegrationError(f"Failed to create lead: {e}")

    def update_lead(self, lead_id: str, update_data: Dict[str, Any]) -> bool:
        """
        Update a lead in Salesforce.

        Args:
            lead_id: Salesforce lead ID
            update_data: Data to update

        Returns:
            True if successful
        """
        try:
            url = f"{self.base_url}/sobjects/Lead/{lead_id}"

            response = self.session.patch(
                url,
                json=update_data,
                headers=self._get_headers(),
                timeout=30
            )

            response.raise_for_status()
            logger.info(f"Lead updated in Salesforce: {lead_id}")

            return True

        except Exception as e:
            logger.error(f"Failed to update Salesforce lead: {e}")
            raise CRMIntegrationError(f"Failed to update lead: {e}")

    def get_lead(self, lead_id: str) -> Dict[str, Any]:
        """
        Get lead details from Salesforce.

        Args:
            lead_id: Salesforce lead ID

        Returns:
            Lead data
        """
        try:
            url = f"{self.base_url}/sobjects/Lead/{lead_id}"

            response = self.session.get(
                url,
                headers=self._get_headers(),
                timeout=30
            )

            return self._handle_response(response)

        except Exception as e:
            logger.error(f"Failed to get Salesforce lead: {e}")
            raise CRMIntegrationError(f"Failed to get lead: {e}")

    def create_opportunity(self, opportunity_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create an opportunity in Salesforce.

        Args:
            opportunity_data: Opportunity data

        Returns:
            Created opportunity information
        """
        try:
            url = f"{self.base_url}/sobjects/Opportunity"

            response = self.session.post(
                url,
                json=opportunity_data,
                headers=self._get_headers(),
                timeout=30
            )

            result = self._handle_response(response)
            logger.info(f"Opportunity created in Salesforce: {result.get('id')}")

            return result

        except Exception as e:
            logger.error(f"Failed to create Salesforce opportunity: {e}")
            raise CRMIntegrationError(f"Failed to create opportunity: {e}")

    def query(self, soql: str) -> List[Dict[str, Any]]:
        """
        Execute SOQL query.

        Args:
            soql: SOQL query string

        Returns:
            Query results
        """
        try:
            url = f"{self.base_url}/query"
            params = {"q": soql}

            response = self.session.get(
                url,
                params=params,
                headers=self._get_headers(),
                timeout=30
            )

            result = self._handle_response(response)
            return result.get("records", [])

        except Exception as e:
            logger.error(f"Failed to execute Salesforce query: {e}")
            raise CRMIntegrationError(f"Query failed: {e}")


class HubSpotIntegrator(BaseCRMIntegrator):
    """HubSpot CRM integration."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize HubSpot integrator.

        Args:
            api_key: HubSpot API key
        """
        super().__init__()

        self.api_key = api_key or os.getenv("HUBSPOT_API_KEY")

        if not self.api_key:
            logger.warning("HubSpot API key not configured")

        self.base_url = "https://api.hubapi.com"

    def _get_headers(self) -> Dict[str, str]:
        """Get API request headers."""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def create_contact(self, contact_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a contact in HubSpot.

        Args:
            contact_data: Contact data

        Returns:
            Created contact information
        """
        try:
            url = f"{self.base_url}/crm/v3/objects/contacts"

            # Map to HubSpot properties
            properties = {
                "email": contact_data.get("contact_email"),
                "firstname": contact_data.get("contact_name", "").split()[0],
                "lastname": " ".join(contact_data.get("contact_name", "").split()[1:]) or "Unknown",
                "jobtitle": contact_data.get("contact_title"),
                "company": contact_data.get("company_name"),
                "industry": contact_data.get("industry"),
                "annualrevenue": str(contact_data.get("annual_revenue", "")),
                "numberofemployees": str(contact_data.get("company_size", "")),
                "hs_lead_status": "NEW"
            }

            response = self.session.post(
                url,
                json={"properties": properties},
                headers=self._get_headers(),
                timeout=30
            )

            result = self._handle_response(response)
            logger.info(f"Contact created in HubSpot: {result.get('id')}")

            return result

        except Exception as e:
            logger.error(f"Failed to create HubSpot contact: {e}")
            raise CRMIntegrationError(f"Failed to create contact: {e}")

    def update_contact(self, contact_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update a contact in HubSpot.

        Args:
            contact_id: HubSpot contact ID
            update_data: Properties to update

        Returns:
            Updated contact information
        """
        try:
            url = f"{self.base_url}/crm/v3/objects/contacts/{contact_id}"

            response = self.session.patch(
                url,
                json={"properties": update_data},
                headers=self._get_headers(),
                timeout=30
            )

            result = self._handle_response(response)
            logger.info(f"Contact updated in HubSpot: {contact_id}")

            return result

        except Exception as e:
            logger.error(f"Failed to update HubSpot contact: {e}")
            raise CRMIntegrationError(f"Failed to update contact: {e}")

    def get_contact(self, contact_id: str) -> Dict[str, Any]:
        """
        Get contact details from HubSpot.

        Args:
            contact_id: HubSpot contact ID

        Returns:
            Contact data
        """
        try:
            url = f"{self.base_url}/crm/v3/objects/contacts/{contact_id}"

            response = self.session.get(
                url,
                headers=self._get_headers(),
                timeout=30
            )

            return self._handle_response(response)

        except Exception as e:
            logger.error(f"Failed to get HubSpot contact: {e}")
            raise CRMIntegrationError(f"Failed to get contact: {e}")

    def create_deal(self, deal_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a deal in HubSpot.

        Args:
            deal_data: Deal data

        Returns:
            Created deal information
        """
        try:
            url = f"{self.base_url}/crm/v3/objects/deals"

            response = self.session.post(
                url,
                json={"properties": deal_data},
                headers=self._get_headers(),
                timeout=30
            )

            result = self._handle_response(response)
            logger.info(f"Deal created in HubSpot: {result.get('id')}")

            return result

        except Exception as e:
            logger.error(f"Failed to create HubSpot deal: {e}")
            raise CRMIntegrationError(f"Failed to create deal: {e}")

    def search(self, object_type: str, filters: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Search for objects in HubSpot.

        Args:
            object_type: Object type (contacts, deals, companies)
            filters: Search filters

        Returns:
            Search results
        """
        try:
            url = f"{self.base_url}/crm/v3/objects/{object_type}/search"

            search_request = {
                "filterGroups": [{"filters": filters}]
            }

            response = self.session.post(
                url,
                json=search_request,
                headers=self._get_headers(),
                timeout=30
            )

            result = self._handle_response(response)
            return result.get("results", [])

        except Exception as e:
            logger.error(f"Failed to search HubSpot: {e}")
            raise CRMIntegrationError(f"Search failed: {e}")


class CRMManager:
    """Unified CRM manager for multiple platforms."""

    def __init__(self):
        """Initialize CRM manager."""
        self.salesforce = SalesforceIntegrator()
        self.hubspot = HubSpotIntegrator()

    def sync_lead_to_crm(self, lead_data: Dict[str, Any], platform: str = "salesforce") -> Dict[str, Any]:
        """
        Sync lead to specified CRM platform.

        Args:
            lead_data: Lead data
            platform: CRM platform (salesforce or hubspot)

        Returns:
            Sync result
        """
        try:
            if platform.lower() == "salesforce":
                return self.salesforce.create_lead(lead_data)
            elif platform.lower() == "hubspot":
                return self.hubspot.create_contact(lead_data)
            else:
                raise ValueError(f"Unsupported CRM platform: {platform}")

        except Exception as e:
            logger.error(f"Failed to sync lead to CRM: {e}")
            raise

    def sync_scored_lead(
        self,
        lead_data: Dict[str, Any],
        score_data: Dict[str, Any],
        platform: str = "salesforce"
    ) -> Dict[str, Any]:
        """
        Sync scored lead with enriched data to CRM.

        Args:
            lead_data: Original lead data
            score_data: Lead score data
            platform: CRM platform

        Returns:
            Sync result
        """
        try:
            # Merge lead data with score
            enriched_data = {
                **lead_data,
                "lead_score": score_data.get("score"),
                "lead_grade": score_data.get("grade"),
                "probability_to_close": score_data.get("probability_to_close"),
                "estimated_value": score_data.get("estimated_deal_value")
            }

            return self.sync_lead_to_crm(enriched_data, platform)

        except Exception as e:
            logger.error(f"Failed to sync scored lead: {e}")
            raise

    def get_platform_health(self) -> Dict[str, Any]:
        """
        Check health of CRM platforms.

        Returns:
            Health status for each platform
        """
        health = {
            "salesforce": {"status": "unknown", "message": ""},
            "hubspot": {"status": "unknown", "message": ""}
        }

        # Check Salesforce
        try:
            if self.salesforce.access_token:
                self.salesforce.query("SELECT Id FROM Lead LIMIT 1")
                health["salesforce"] = {"status": "healthy", "message": "Connected"}
            else:
                health["salesforce"] = {"status": "not_configured", "message": "No credentials"}
        except Exception as e:
            health["salesforce"] = {"status": "error", "message": str(e)}

        # Check HubSpot
        try:
            if self.hubspot.api_key:
                self.hubspot.search("contacts", [])
                health["hubspot"] = {"status": "healthy", "message": "Connected"}
            else:
                health["hubspot"] = {"status": "not_configured", "message": "No credentials"}
        except Exception as e:
            health["hubspot"] = {"status": "error", "message": str(e)}

        return health
