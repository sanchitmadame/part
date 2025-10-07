import logging
from typing import Dict, Type, Optional
from django.core.exceptions import ImproperlyConfigured

# Import from your document's structure
from .base import IExternalSystemAdapter
from .models import ExternalSystem

logger = logging.getLogger(__name__)

# Private registry dictionary exactly as shown in document
_adapter_registry: Dict[str, Type[IExternalSystemAdapter]] = {}

def register_adapter(cls: Type[IExternalSystemAdapter]) -> Type[IExternalSystemAdapter]:
    """
    Class decorator to register adapters exactly as shown in document.
    Matches the implementation from your provided code.
    """
    if not hasattr(cls, 'adapter_name') or not cls.adapter_name:
        raise TypeError(
            f"Adapter class {cls.__name__} must define a 'adapter_name' class attribute."
        )

    adapter_name = cls.adapter_name.lower()

    if adapter_name in _adapter_registry:
        logger.warning(
            f"Adapter with name '{adapter_name}' is being re-registered. "
            f"Last registration for {cls.__name__} will be used."
        )

    _adapter_registry[adapter_name] = cls
    logger.info(
        f"Adapter '{adapter_name}' for class {cls.__name__} registered successfully."
    )
    return cls


def get_adapter(adapter_name: str) -> Optional[IExternalSystemAdapter]:
    """
    Enhanced version with more debugging
    """
    adapter_name_lower = adapter_name.lower()

    # Debug: Print all registered adapters
    print(f"DEBUG: All registered adapters: {_adapter_registry.keys()}")

    adapter_class = _adapter_registry.get(adapter_name_lower)

    if not adapter_class:
        logger.error(f"Adapter '{adapter_name_lower}' not found. Available: {list(_adapter_registry.keys())}")
        return None

    try:
        system_config = ExternalSystem.objects.get(
            adapter_name__iexact=adapter_name_lower,
            is_active=True
        )
        return adapter_class(system_config)
    except ExternalSystem.DoesNotExist:
        logger.error(f"No active ExternalSystem config for '{adapter_name_lower}'")
        return None

def get_adapter_class(adapter_name: str) -> Type[IExternalSystemAdapter]:
    """
    Additional helper function that might be useful.
    Gets the adapter class without instantiating it.
    """
    adapter_name_lower = adapter_name.lower()
    return _adapter_registry.get(adapter_name_lower)

def get_registered_adapters() -> Dict[str, Type[IExternalSystemAdapter]]:
    """
    Returns a copy of the adapter registry.
    Useful for debugging and testing.
    """
    return _adapter_registry.copy()