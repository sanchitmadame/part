# common_data_sync/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from django.db import models


# --- 1. The Mapper Interface ---
class IExternalSystemMapper(ABC):
    """
    Abstract Base Class for a Mapper.
    The Mapper is responsible for all data transformation logic between external systems and canonical models.
    """

    @abstractmethod
    def to_canonical(self, external_data: Any, context: Dict[str, Any]) -> models.Model:
        """
        Transforms external system data into a canonical Django model instance.

        Args:
            external_data: Data object from external system (dict or SDK object)
            context: Must include 'external_system' and 'entity_type'

        Returns:
            Saved Django model instance (created or updated)
        """
        pass

    @abstractmethod
    def from_canonical(self, canonical_model: models.Model, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transforms canonical Django model into external system's API format.

        Args:
            canonical_model: Local Django model instance
            context: Includes intended action ('create', 'update')

        Returns:
            Dictionary formatted for external system's API
        """
        pass


# --- 2. The Client Interface ---
class IExternalSystemClient(ABC):
    """
    Abstract Base Class for a Client.
    Handles API communication with external systems.
    """

    @abstractmethod
    def __init__(self, config: Dict[str, Any]):
        """
        Initializes client with credentials and endpoint details.

        Args:
            config: 'configuration_details' JSON from External_Systems model
        """
        pass

    @abstractmethod
    def get_entity(self, entity_id: str, context: Dict[str, Any]) -> Any:
        """
        Fetches a single entity from external system.

        Args:
            entity_id: Unique identifier in external system
            context: Includes 'entity_type'

        Returns:
            Raw data for the entity
        """
        pass

    @abstractmethod
    def get_entity_list(self, params: Optional[Dict[str, Any]], context: Dict[str, Any]) -> List[Any]:
        """
        Fetches list of entities from external system.

        Args:
            params: Query parameters for API call
            context: Includes 'entity_type'

        Returns:
            List of raw data objects
        """
        pass

    @abstractmethod
    def create_entity(self, data: Dict[str, Any], context: Dict[str, Any]) -> Any:
        """
        Creates new entity in external system.

        Args:
            data: Formatted payload from Mapper
            context: Includes 'entity_type'

        Returns:
            Raw data of newly created entity
        """
        pass

    @abstractmethod
    def update_entity(self, entity_id: str, data: Dict[str, Any], context: Dict[str, Any]) -> Any:
        """
        Updates existing entity in external system.

        Args:
            entity_id: Unique identifier in external system
            data: Formatted payload for update
            context: Includes 'entity_type' and 'action'

        Returns:
            Raw data of updated entity
        """
        pass


# --- 3. The Adapter Interface ---
class IExternalSystemAdapter(ABC):
    """
    Abstract Base Class for an Adapter.
    Orchestrates Client and Mapper for core integration logic.
    """

    adapter_name: str  # Unique identifier (e.g., 'hostfully', 'stripe')

    @abstractmethod
    def __init__(self, external_system_config: 'External_Systems'):
        """
        Initializes adapter with database configuration.

        Args:
            external_system_config: External_Systems model instance
        """
        self.client: IExternalSystemClient
        self.mapper: IExternalSystemMapper
        self.config_model = external_system_config

    @abstractmethod
    def register_webhook_on_pms(self, request_data: dict):
        """This should register the webhook on the PMS system via API"""
        pass


    @abstractmethod
    def handle_webhook(self, payload: Dict[str, Any], headers: Dict[str, Any], event_log_id: int):
        """
        Handles incoming webhook payload.
        Should queue background task and execute quickly.

        Args:
            payload: JSON body of webhook request
            headers: HTTP headers for signature verification
            event_log_id: ID of logged event in External_System_Webhook_Events
        """
        pass

    @abstractmethod
    def pull_updates(self, context: Dict[str, Any]):
        """
        Initiates pull of data from external system.
        Typically called by scheduled sync job.

        Args:
            context: Includes 'entity_type' and 'params'
        """
        pass

    @abstractmethod
    def push_update(self, local_entity: models.Model, context: Dict[str, Any]):
        """
        Initiates push of local data change to external system.
        Typically called by background task after local event.

        Args:
            local_entity: Django model instance that changed
            context: Includes 'entity_type' and 'action'
        """
        pass