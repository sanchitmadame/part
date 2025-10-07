import logging
from typing import Dict, Any, List, Optional
from django.conf import settings

from apps.common.helpers.response import CustomResponse
from apps.common_data_sync.base import IExternalSystemClient

logger = logging.getLogger(__name__)


class HostfullyClient(IExternalSystemClient):
    """
    Wrapper for hostfully-python SDK.
    Implements IExternalSystemClient interface while delegating to actual SDK.
    """

    cust_response = CustomResponse()

    def __init__(self, config: Dict[str, Any]):
        """Initialize with configuration from External_Systems"""
        # Check if Hostfully is enabled
        if not getattr(settings, 'HOSTFULLY_ENABLED', True):  # Default to True
            raise ValueError("Hostfully integration is disabled. Set DJANGO_HOSTFULLY_ENABLED=True to enable.")
        
        # Import Hostfully SDK
        try:
            import hostfully
            from hostfully import Client
            from hostfully.models.webhook import WebhookCreate
            from hostfully.exceptions import (
                HostfullyException, 
                AuthenticationError, 
                InvalidRequestError, 
                RateLimitError
            )
        except ImportError as e:
            logger.error(f"Hostfully SDK not installed: {e}")
            raise ImportError("Cannot initialize HostfullyClient: SDK not installed. Install with: pip install hostfully-python")

        self.api_key = config.get("api_key")
        if not self.api_key:
            raise ValueError("Hostfully API Key missing in configuration.")

        try:
            self.sdk_client = Client(api_key=self.api_key)
            self.SAMPLE_AGENCY_UID = '2da5f9fe-4bfc-4367-a30c-28aaad9f1a7c'
            self.CALLBACK_URL_HERE = 'https://historical-aye-ratios-certified.trycloudflare.com/api/v3/pms/webhook/ingress/'
        except Exception as e:
            logger.error(f"Failed to initialize Hostfully SDK: {e}", exc_info=True)
            raise

    def create_webhook(self, data):
        try:
            from hostfully.models.webhook import WebhookCreate
            from hostfully.exceptions import InvalidRequestError, AuthenticationError, RateLimitError
            
            agency_payload = WebhookCreate(
                webhook_type="POST_JSON",
                event_type=data.get('event_type'),
                callback_url=self.CALLBACK_URL_HERE,
                agency_uid=self.SAMPLE_AGENCY_UID,
                object_uid=self.SAMPLE_AGENCY_UID
            )
            agency_webhook = self.sdk_client.webhooks.create(payload=agency_payload)
            return agency_webhook, True, True

        except InvalidRequestError:
            return self.cust_response.error_response({}, "Webhook event already exists", 409), False, True

        except AuthenticationError:
            return self.cust_response.error_response({}, "Authentication failed. Please check your API key", 401), False, True

        except RateLimitError:
            return self.cust_response.error_response({}, "Rate limit exceeded. Please try again later", 429), False, True

        except Exception as e:
            return self.cust_response.error_response({}, str(e), 500), False, False

    def get_entity_list(self, params: Optional[Dict[str, Any]] = None,
                        context: Optional[Dict[str, Any]] = None) -> List[Any]:
        """Fetch list of entities from Hostfully"""
        pass

    def get_entity(self, entity_id: str,
                   context: Optional[Dict[str, Any]] = None) -> Any:
        """Fetch single entity from Hostfully"""
        pass

    def create_entity(self, data: Dict[str, Any],
                      context: Optional[Dict[str, Any]] = None) -> Any:
        """Create entity in Hostfully"""
        pass

    def update_entity(self, entity_id: str, data: Dict[str, Any],
                      context: Optional[Dict[str, Any]] = None) -> Any:
        """Update entity in Hostfully"""
        pass