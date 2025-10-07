import logging
from typing import Dict, Any
from django.db import models

from .registry import get_adapter
from .tasks import push_entity_update_task, pull_updates_task

logger = logging.getLogger(__name__)


class SyncFacade:
    """
    Provides a simplified, high-level interface to the complex data synchronization framework.

    This is the primary entry point for other parts of the application (e.g., business logic in
    service layers, webhook views) to interact with the sync system. It hides the
    internal complexity of registries, adapters, clients, and mappers.
    """

    def process_incoming_webhook(
            self,
            adapter_name: str,
            event_log_id: int,
            payload: Dict[str, Any],
            headers: Dict[str, Any]
    ) -> None:
        """
        Processes a validated and logged incoming webhook event.

        This method finds the appropriate adapter and delegates the handling, which
        typically involves queuing a specific background task for processing.

        Args:
            adapter_name (str): The name of the adapter to handle this webhook (e.g., 'hostfully').
            event_log_id (int): The primary key of the logged event in ExternalSystemWebhookEvent.
            payload (Dict[str, Any]): The JSON payload from the webhook.
            headers (Dict[str, Any]): The HTTP headers from the webhook.
        """
        logger.info(f"Facade: Processing incoming webhook for adapter '{adapter_name}' (Event ID: {event_log_id}).")
        adapter = get_adapter(adapter_name)
        if not adapter:
            # The view already logged the event, so we just log the failure to find an adapter.
            # An admin would see this log and the webhook event stuck in 'Received' status.
            logger.error(
                f"Facade: No adapter found in registry for '{adapter_name}'. Cannot process webhook event {event_log_id}.")
            # You might want to update the event log status to an error state here.
            return

        try:
            # Delegate to the specific adapter's handler.
            # The adapter is responsible for queuing the actual processing task.
            adapter.handle_webhook(payload=payload, headers=headers, event_log_id=event_log_id)
        except Exception as e:
            logger.error(
                f"Facade: Adapter '{adapter_name}' failed to handle webhook event {event_log_id}. Error: {e}",
                exc_info=True
            )
            # Re-raise the exception so the calling view can handle it (e.g., log it against the event).
            raise

    def trigger_pull_sync(self, adapter_name: str, context: Dict[str, Any]) -> None:
        """
        Initiates a pull-based data synchronization task.

        This is typically called by a scheduled job (e.g., from `run_sync_job` task).

        Args:
            adapter_name (str): The name of the adapter to perform the pull.
            context (Dict[str, Any]): Context for the pull, e.g., {'entity_type': 'property'}.
        """
        logger.info(f"Facade: Queuing PULL sync task for adapter '{adapter_name}' with context: {context}.")

        # Queue the generic pull task. This keeps the scheduler's job lightweight.
        pull_updates_task.delay(adapter_name=adapter_name, context=context)

    def trigger_push_sync(self, adapter_name: str, local_entity: models.Model) -> None:
        """
        Initiates a push-based data synchronization task for a local entity change.

        This is called by application business logic (e.g., after a booking is confirmed).
        It queues a background task to avoid blocking the user's request.

        Args:
            adapter_name (str): The name of the adapter to push data to.
            local_entity (models.Model): The Django model instance that has been created or updated.
        """
        # We need to pass information that is safe for Celery serialization.
        # It's best practice to pass primary keys rather than full model objects.
        entity_type = f"{local_entity._meta.app_label}.{local_entity._meta.model_name}"
        entity_pk = local_entity.pk

        logger.info(
            f"Facade: Queuing PUSH sync task for adapter '{adapter_name}' for entity {entity_type} with PK {entity_pk}.")

        # Queue the generic push task.
        push_entity_update_task.delay(
            adapter_name=adapter_name,
            entity_type=entity_type,
            entity_pk=entity_pk
        )


# Create a singleton instance for easy use throughout the project.
# In your services or views, you can `from .facade import sync_facade`.
sync_facade = SyncFacade()
