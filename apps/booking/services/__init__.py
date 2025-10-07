"""
Booking services package initializer.

Exports:
- BookingService (modern service layer)
- BookingEligibleService, BookingCreateService, BookingEditService (legacy services for backward compatibility)
"""

# Modern standardized service
from .booking_service import BookingService

# Backward compatibility: re-export legacy services from module `apps.booking.services` (services.py)
try:
    # Import legacy classes from the sibling module file services.py
    from ..services import (
        BookingEligibleService,
        BookingCreateService,
        BookingEditService,
    )  # type: ignore
except Exception:
    # If legacy module or classes are missing, keep package importable
    BookingEligibleService = None  # type: ignore
    BookingCreateService = None  # type: ignore
    BookingEditService = None  # type: ignore

__all__ = [
    "BookingService",
    "BookingEligibleService",
    "BookingCreateService",
    "BookingEditService",
]
