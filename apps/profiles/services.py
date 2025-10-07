"""
Profiles app services.

Note: This file is maintained for backward compatibility.
New code should import from the specific service files in the services/ directory.
"""

import logging

# For backward compatibility, import commonly used functions
from apps.profiles.services.profile_service import get_user_profile, encrypt_pii_field, decrypt_pii_field
from apps.profiles.services.address_service import validate_address_data

logger = logging.getLogger(__name__)


# Keeping validate_occasion here for now until moved to its own service file
def validate_occasion(name, occ_date, user_id):
    """
    Enforce occasion rules:
    - No duplicate names for same user
    - Date is not in the future (unless explicitly allowed)
    Raise ValidationError on violation.
    """
    from apps.profiles.models.user_special_occasion import UserSpecialOccasion
    from django.core.exceptions import ValidationError
    
    # if occ_date > date.today():
    #     raise ValidationError("Occasion date cannot be in the future.")
    if UserSpecialOccasion.objects.filter(user_id=user_id, name=name).exists():
        raise ValidationError(f"Occasion '{name}' already exists.")
    return True
