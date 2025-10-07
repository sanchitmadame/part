# apps/pms/adapters/hostfully.py
import logging
from typing import Dict, Any
from django.conf import settings
from django.db import models

# Import from the generic sync framework
from apps.common_data_sync.base import IExternalSystemAdapter
from apps.common_data_sync.registry import register_adapter
from apps.common_data_sync.models import ExternalSystemWebhookEvent, ExternalSystem

from ..clients.hostfully_client import HostfullyClient
from ..mappers.hostfully_mapper import HostfullyMapper

logger = logging.getLogger(__name__)


@register_adapter
class HostfullyAdapter(IExternalSystemAdapter):
    """
    Adapter for the Hostfully PMS.
    This class implements the generic IExternalSystemAdapter interface, orchestrating
    the HostfullyClient and HostfullyMapper to perform sync operations.
    """
    adapter_name = "hostfully"

    def __init__(self, external_system_config: 'ExternalSystem'):
        """
        Initializes the adapter with its configuration from the database.
        """
        # Check if Hostfully is enabled (default to True)
        if not getattr(settings, 'HOSTFULLY_ENABLED', True):
            raise ValueError("Hostfully integration is disabled. Set DJANGO_HOSTFULLY_ENABLED=True to enable.")
        
        self.config_model = external_system_config
        self.config = external_system_config.configuration_details or {}
        self.client = HostfullyClient(self.config)

    def register_webhook_on_pms(self, request_data: dict):
        """
        Actual API call to Hostfully to register a webhook
        """
        return self.client.create_webhook(request_data)

    def handle_webhook(self, payload: Dict[str, Any], headers: Dict[str, Any], event_log_id: int):
        """
        Handles an incoming webhook from Hostfully by queuing a specific background task.
        """
        pass

    def pull_updates(self, context: Dict[str, Any]):
        """
        Initiates a PULL of data from Hostfully.
        """
        pass

    def push_update(self, local_entity: models.Model, context: Dict[str, Any]):
        """ 
        Initiates a PUSH of a local data change to Hostfully.
        """
        pass