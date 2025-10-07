# Import all adapters - they will handle their own enable/disable logic
try:
    from . import hostfully
except ImportError as e:
    # Log the error but don't fail - the adapter will handle missing SDK gracefully
    import logging
    logger = logging.getLogger(__name__)
    logger.warning(f"Could not import hostfully adapter: {e}")