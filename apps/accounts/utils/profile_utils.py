"""
Profile utility functions for mapping new profiles to legacy formats.
"""


def derive_account_type_from_profile(profile_id):
    """
    Map new API profile IDs to legacy Account_type_CHOICES integers.
    """
    mapping = {
        "CO_OWNER": 4,  # Co-owner
        "BROKER": 5,  # Broker
        "DEVELOPER": 8,  # Property-developer
        "RENTER_CUSTOMER": 2,  # Guest
        "LANDLORD": 7,  # Landlord
        "FRACTIONAL_INVESTOR": 2,  # Guest
        "INDIVIDUAL_SELLER": 5,  # Broker
    }
    return mapping.get(profile_id, 2)  # default to Guest


def derive_legacy_flags_from_profile(profile_display_name):
    """
    Map new profile to legacy role flags for consistent API responses.
    """
    mapping = {
        "CO_OWNER": {"is_co_owner": True, "is_landlord": False, "is_investor": False},
        "LANDLORD": {"is_co_owner": False, "is_landlord": True, "is_investor": False},
        "FRACTIONAL_INVESTOR": {"is_co_owner": False, "is_landlord": False, "is_investor": True},
        # Default for other profiles
    }
    return mapping.get(profile_display_name, {"is_co_owner": False, "is_landlord": False, "is_investor": False})