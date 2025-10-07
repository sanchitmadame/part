# User Utilities

This module provides utilities for working with the `accounts.User` model. Legacy user support has been removed as part of the migration to the new user system.

## Overview

The user utilities provide helper functions for working with the new user model:
- **Current**: `apps.accounts.models.User` (UUID ID, `primary_email` field)

## Available Functions

### Utility Functions

#### `get_user_email(user: User) -> str`
Gets email from user instance.

```python
from apps.accounts.utils.hybrid_user import get_user_email

email = get_user_email(user)  # Returns user.primary_email
```

#### `get_user_id(user: User) -> str`
Gets ID from user instance.

```python
from apps.accounts.utils.hybrid_user import get_user_id

user_id = get_user_id(user)  # Returns UUID string
```

## Usage Patterns

### Working with User Model

```python
from apps.accounts.models import User
from apps.accounts.utils.hybrid_user import get_user_email, get_user_id

def process_user(user):
    email = get_user_email(user)
    user_id = get_user_id(user)
    # Process user data
    return {"email": email, "id": user_id}
```

### Working with Foreign Keys

```python
from apps.accounts.models import User
from apps.accounts.models.tokens import VerificationToken

def create_verification_token(user_id):
    # VerificationToken.user is a ForeignKey to User model
    user = User.objects.get(user_id=user_id)
    token = VerificationToken.objects.create(user=user, ...)
    return token
```

## Error Handling

Handle `DoesNotExist` exceptions when looking up users:

```python
from apps.accounts.models import User
from django.core.exceptions import ObjectDoesNotExist

try:
    user = User.objects.get(primary_email="user@example.com")
except User.DoesNotExist:
    # Handle user not found
    pass
```

## Best Practices

1. **Use direct User model queries** for new functionality
2. **Handle errors gracefully** with try/catch blocks
3. **Use utility functions** for consistent email/ID access
4. **Document expected model** in your functions
5. **Test with valid User instances** in your unit tests

## Testing

Run the user utility tests:

```bash
python manage.py test apps.accounts.tests.test_user_utils
```

The tests cover:
- User utility function behavior
- Error handling for invalid inputs
- Edge cases and validation 