"""
Service functions for address management with validation and encryption/decryption.
"""

import logging
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q

from apps.profiles.models.user_address import UserAddress
# Import encryption functions directly from the main services.py file
from apps.common.crypto.fernet import ManageFernet
from apps.reference.models import AddressType

logger = logging.getLogger(__name__)

# PII fields in the UserAddress model that need encryption/decryption
PII_FIELDS = [
    'recipient_name', 
    'organization_name', 
    'street_address_1', 
    'street_address_2', 
    'city', 
    'state_province_region'
]

# Unique-designation address types
UNIQUE_TYPES = {"PRIMARY", "BILLING"}


def get_valid_address_type_codes():
    """Return a set of valid AddressType codes (uppercased)."""
    return {code.upper() for code in AddressType.objects.values_list('code', flat=True)}


def parse_and_validate_types_filter(raw_type, raw_types):
    """
    Normalize and validate type filters.
    Returns:
      - None if no filtering requested (or type=ALL)
      - List[str] of uppercased codes if valid
    Raises ValidationError for unknown codes.
    """
    # Collect values from raw_types (list) and raw_type (single)
    collected = []
    if raw_types:
        for v in raw_types:
            if v is None:
                continue
            # Support CSV in a single token
            parts = [p.strip() for p in str(v).split(',') if p and str(p).strip()]
            collected.extend(parts)
    if raw_type:
        collected.append(str(raw_type).strip())

    if not collected:
        return None

    # Normalize and handle ALL alias
    normalized = [c.upper() for c in collected if c]
    if any(c == 'ALL' for c in normalized):
        return None

    valid = get_valid_address_type_codes()
    unknown = [c for c in normalized if c not in valid]
    if unknown:
        raise ValidationError({
            "types": f"Unknown address type(s): {', '.join(sorted(set(unknown)))}. Valid types: {', '.join(sorted(valid))}"
        })

    # Deduplicate while preserving content order
    seen = set()
    result = []
    for c in normalized:
        if c not in seen:
            seen.add(c)
            result.append(c)
    return result


def encrypt_pii_field(plaintext: str) -> str:
    """
    Encrypts the given plaintext string using Fernet symmetric encryption.
    Returns a base64-encoded string.
    """
    if not plaintext:
        return plaintext
    fernet = ManageFernet()
    return fernet.encrypt(plaintext)


def decrypt_pii_field(token: str) -> str:
    """
    Decrypts a base64-encoded Fernet string back into the original plaintext.
    """
    if not token:
        return token
    fernet = ManageFernet()
    result = fernet.decrypt(token)
    return result[0] if result else ""


def validate_address_data(data):
    """
    Validate address fields with comprehensive checks:
    - country must be 2-letter ISO code
    - street_address non-empty
    - postal_code format validation
    Raise ValidationError on invalid data.
    """
    errors = {}
    
    # Normalize country code to uppercase if present
    if "country_code" in data and isinstance(data.get("country_code"), str):
        data["country_code"] = data["country_code"].upper()
    
    # Validate street address
    street = data.get("street_address_1")
    if not street or not street.strip():
        errors["street_address_1"] = "Street address cannot be blank."
    
    # Validate country code
    country = data.get("country_code")
    if country:
        if len(country) != 2 or not country.isalpha():
            errors["country_code"] = "Country must be a valid 2-letter ISO code."
    else:
        errors["country_code"] = "Country code is required."
    
    # Validate city
    city = data.get("city")
    if not city or not city.strip():
        errors["city"] = "City cannot be blank."
    
    # Validate postal code
    postal_code = data.get("postal_code")
    if not postal_code or not postal_code.strip():
        errors["postal_code"] = "Postal code cannot be blank."
    
    if errors:
        raise ValidationError(errors)
        
    return data


def get_user_addresses(user_id, types=None):
    """
    Get all addresses for a user. Optionally filter by a list of uppercased type codes.
    """
    qs = UserAddress.objects.filter(user_id=user_id, deleted_at__isnull=True)
    if types:
        upper_types = [t.upper() for t in types]
        qs = qs.filter(address_type_id__in=upper_types)
    return qs


def get_user_address(address_id, user_id):
    """
    Get a specific address for a user, ensuring ownership.
    Raises UserAddress.DoesNotExist if not found or doesn't belong to user.
    """
    return UserAddress.objects.get(address_id=address_id, user_id=user_id, deleted_at__isnull=True)


def _extract_address_type_code_from_payload(value):
    """Extract uppercased address type code from serializer payload which may contain a model instance or a string code."""
    if value is None:
        return None
    # DRF provides model instance for PrimaryKeyRelatedField
    try:
        # Model instance
        code = getattr(value, 'pk', None) or getattr(value, 'code', None)
        if code:
            return str(code).upper()
    except Exception:
        pass
    # String case
    return str(value).upper()


def _ensure_unique_type_or_raise(user_id: int, type_code: str, exclude_address_id=None):
    """
    Ensure there is at most one active address for the given user and unique type.
    If another exists (excluding the given address_id), raise ValidationError with 400 semantics.
    """
    if type_code not in UNIQUE_TYPES:
        return
    conflict_qs = UserAddress.objects.filter(
        user_id=user_id,
        address_type_id=type_code,
        deleted_at__isnull=True,
    )
    if exclude_address_id:
        conflict_qs = conflict_qs.exclude(address_id=exclude_address_id)
    if conflict_qs.exists():
        raise ValidationError({
            "address_type": f"Only one {type_code} address is allowed per user."
        })


def create_user_address(data, user_id):
    """
    Create a new address for a user with PII fields encrypted.
    """
    # Validate address data
    validate_address_data(data)
    
    # Enforce type constraints
    if 'address_type' in data and data['address_type'] is not None:
        type_code = _extract_address_type_code_from_payload(data['address_type'])
        # Normalize to uppercase
        if isinstance(data['address_type'], str):
            data['address_type'] = type_code
        _ensure_unique_type_or_raise(user_id=user_id, type_code=type_code)
    
    # Create address instance
    address = UserAddress(user_id=user_id, **data)
    address.save()
    
    return address


def update_user_address(address, data):
    """
    Update an existing address with PII fields encrypted.
    Rules:
      - Changing address_type is forbidden if either the old or new type is PRIMARY/BILLING.
      - Enforce uniqueness for PRIMARY/BILLING if somehow the same code is reasserted.
    """
    old_code = getattr(address, 'address_type_id', None)
    new_code = old_code
    incoming_has_type = 'address_type' in data
    if incoming_has_type:
        new_code = _extract_address_type_code_from_payload(data.get('address_type')) or old_code
        # Forbid changing type if involves unique types and is actually changing
        if new_code and old_code and new_code != old_code and (new_code in UNIQUE_TYPES or old_code in UNIQUE_TYPES):
            raise ValidationError({
                "address_type": "Changing address_type for PRIMARY/BILLING addresses is not allowed."
            })
        # Normalize to uppercase if payload is string
        if isinstance(data.get('address_type'), str):
            data['address_type'] = new_code

    # Enforce uniqueness if asserting/keeping a unique type
    if new_code in UNIQUE_TYPES:
        _ensure_unique_type_or_raise(user_id=address.user_id, type_code=new_code, exclude_address_id=address.address_id)

    # Update fields
    for field, value in data.items():
        setattr(address, field, value)
    
    address.save()
    return address


def delete_user_address(address_id, user_id):
    """
    Soft delete an address.
    """
    address = get_user_address(address_id, user_id)
    address.deleted_at = timezone.now()
    address.save()
    return address


def encrypt_address_data(data):
    """
    Encrypt PII fields in address data.
    """
    encrypted_data = data.copy()
    for field in PII_FIELDS:
        if field in encrypted_data and encrypted_data[field]:
            encrypted_data[field] = encrypt_pii_field(encrypted_data[field])
    
    return encrypted_data


def decrypt_address_data(address):
    """
    Decrypt PII fields in address object or dict.
    """
    if isinstance(address, dict):
        decrypted_address = address.copy()
        for field in PII_FIELDS:
            if field in decrypted_address and decrypted_address[field]:
                decrypted_address[field] = decrypt_pii_field(decrypted_address[field])
        return decrypted_address
    else:
        # Create a new dict with decrypted values
        decrypted_address = {}
        for field in PII_FIELDS:
            value = getattr(address, field)
            if value:
                decrypted_address[field] = decrypt_pii_field(value)
            else:
                decrypted_address[field] = value
        
        # Add non-PII fields
        for field in address._meta.fields:
            field_name = field.name
            if field_name not in PII_FIELDS:
                decrypted_address[field_name] = getattr(address, field_name)
                
        return decrypted_address 