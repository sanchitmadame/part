# Unified Notifications Module

The unified notifications module provides a centralized system for managing all notification channels (Email, SMS, WhatsApp) across the Partment API. This module consolidates previously scattered notification functionality into a single, maintainable service.

## Features

- **Multi-Channel Support**: Email, SMS, WhatsApp notifications through a single interface
- **Template Management**: Centralized template system with versioning
- **Delivery Tracking**: Complete audit trail and delivery status monitoring
- **User Preferences**: Respect user notification preferences per channel
- **Async Processing**: Celery integration for background notification delivery
- **Provider Abstraction**: Support for multiple providers per channel
- **Retry Logic**: Intelligent retry with exponential backoff
- **Admin Interface**: Django admin for template and notification management

## Architecture

```
apps/notifications/
├── models/           # Core notification models
├── services/         # Notification services (Email, SMS, WhatsApp)
├── tasks/           # Celery tasks for async processing
├── fixtures/        # Default notification templates
├── admin.py         # Django admin interface
└── compat.py        # Backward compatibility wrappers
```

## Quick Start

### 1. Basic Usage

```python
from apps.notifications.services import NotificationService

# Initialize service
notification_service = NotificationService()

# Send email notification
result = notification_service.send_notification(
    template_name='email_verification',
    recipient={'email': 'user@example.com', 'name': 'John Doe'},
    context={'verification_code': '123456', 'verification_url': 'https://...'},
    channel='EMAIL'
)

# Send SMS notification
result = notification_service.send_notification(
    template_name='sms_verification',
    recipient={'phone': '+1234567890', 'name': 'John Doe'},
    context={'verification_code': '123456'},
    channel='SMS'
)
```

### 2. Using User Objects

```python
from apps.accounts.models import User

user = User.objects.get(primary_email='user@example.com')

# Send notification to user (auto-detects available channels)
result = notification_service.send_notification(
    template_name='welcome_email',
    recipient=user,
    context={'user_name': user.first_name}
)
```

### 3. Bulk Notifications

```python
# Send to multiple recipients
recipients = [
    {'email': 'user1@example.com', 'name': 'User 1'},
    {'email': 'user2@example.com', 'name': 'User 2'},
]

result = notification_service.send_bulk_notification(
    template_name='newsletter',
    recipients=recipients,
    context={'newsletter_content': '...'},
    batch_name='Monthly Newsletter'
)
```

### 4. Async Processing

```python
from apps.notifications.tasks import send_notification_task

# Queue notification for background processing
send_notification_task.delay(
    template_name='booking_confirmation',
    recipient_info={'email': 'user@example.com'},
    context={'booking_id': '12345', 'property_name': 'Beach House'}
)
```

## Backward Compatibility

For existing code, use the compatibility wrappers:

```python
from apps.notifications.compat import EmailNotificationCompat

# Drop-in replacement for existing EmailNotification classes
email_service = EmailNotificationCompat()
result = email_service.send_verification_email(
    user_email='user@example.com',
    verification_code='123456',
    user_name='John Doe'
)
```

## Available Templates

The module comes with pre-built templates:

- **email_verification** - Email address verification
- **password_reset** - Password reset emails
- **welcome_email** - Welcome emails for new users
- **sms_verification** - SMS verification codes
- **sms_2fa** - Two-factor authentication SMS
- **whatsapp_verification** - WhatsApp verification codes
- **booking_confirmation** - Booking confirmation emails
- **payment_confirmation** - Payment confirmation emails

## Template Management

### Creating Templates

Templates can be created via Django admin or programmatically:

```python
from apps.notifications.models import NotificationTemplate

template = NotificationTemplate.objects.create(
    name='custom_template',
    template_type='EMAIL',
    channel_id='EMAIL',
    subject='Custom Subject: {title}',
    body_text='Hello {user_name}, {message}',
    body_html='<h1>Hello {user_name}</h1><p>{message}</p>',
    variables={
        'user_name': 'User display name',
        'title': 'Email title',
        'message': 'Email message content'
    }
)
```

### Template Variables

Templates support Python string formatting:

```python
# Template content
"Hello {user_name}, your code is {verification_code}"

# Context
context = {
    'user_name': 'John Doe',
    'verification_code': '123456'
}

# Result
"Hello John Doe, your code is 123456"
```

## Delivery Tracking

### Check Notification Status

```python
# Get notification status
result = notification_service.get_notification_status(log_id='...')
print(f"Status: {result.data['status']}")
print(f"Delivered: {result.data['is_successful']}")
```

### Retry Failed Notifications

```python
# Retry failed notification
result = notification_service.retry_failed_notification(log_id='...')
```

### Admin Interface

Access the Django admin at `/admin/notifications/` to:
- View notification logs and delivery status
- Manage templates and versions
- Monitor batch processing
- Retry failed notifications

## User Preferences

The system respects user notification preferences:

```python
from apps.profiles.models import UserNotificationPreference

# Set user preferences
UserNotificationPreference.objects.create(
    user=user,
    notification_type='booking_confirmation',
    channel_id='EMAIL',
    is_enabled=True
)

# Notifications will only be sent via enabled channels
```

## Configuration

Add to Django settings:

```python
# Email settings
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
DEFAULT_FROM_EMAIL = 'noreply@partment.co'

# SMS settings (when provider is integrated)
SMS_PROVIDER = 'twilio'
SMS_API_KEY = 'your_api_key'
SMS_FROM_NUMBER = '+1234567890'

# WhatsApp settings (when provider is integrated)
WHATSAPP_PROVIDER = 'whatsapp_business'
WHATSAPP_API_KEY = 'your_api_key'
```

## Migration from Legacy Code

### Step 1: Replace Email Services

```python
# Old code
from apps.accounts.core.email import EmailNotification
email_service = EmailNotification()
email_service.send_verification_email(...)

# New code
from apps.notifications.compat import EmailNotificationCompat
email_service = EmailNotificationCompat()
email_service.send_verification_email(...)
```

### Step 2: Update Celery Tasks

```python
# Old code
from apps.accounts.tasks.email_notification import send_signup_email

# New code
from apps.notifications.tasks import send_notification_task
send_notification_task.delay(
    template_name='email_verification',
    recipient_info={'email': user_email},
    context={'verification_code': code}
)
```

### Step 3: Migrate Templates

Move existing email templates to the unified template system via Django admin or data migration.

## Error Handling

The service provides comprehensive error handling:

```python
result = notification_service.send_notification(...)

if result.success:
    print(f"Notification sent: {result.message}")
    print(f"Log ID: {result.data['log_id']}")
else:
    print(f"Failed to send: {result.message}")
    # Handle error appropriately
```

## Monitoring and Analytics

### Delivery Metrics

```python
from apps.notifications.models import NotificationLog

# Get delivery statistics
total_sent = NotificationLog.objects.filter(status='SENT').count()
total_failed = NotificationLog.objects.filter(status='FAILED').count()
delivery_rate = (total_sent / (total_sent + total_failed)) * 100
```

### Performance Monitoring

Monitor notification performance through:
- Django admin interface
- Database queries on NotificationLog model
- Celery task monitoring
- Provider webhook status updates

## Provider Integration

### SMS Providers

To integrate SMS providers (e.g., Twilio):

1. Update `apps/notifications/services/sms_service.py`
2. Implement `_send_sms()` method with actual provider API
3. Add provider configuration to settings

### WhatsApp Providers

To integrate WhatsApp providers:

1. Update `apps/notifications/services/whatsapp_service.py`
2. Implement `_send_whatsapp()` method with provider API
3. Add webhook endpoints for delivery status

## Testing

```python
# Test notification sending
from django.test import TestCase
from apps.notifications.services import NotificationService

class NotificationTestCase(TestCase):
    def test_send_email_notification(self):
        service = NotificationService()
        result = service.send_notification(
            template_name='email_verification',
            recipient={'email': 'test@example.com'},
            context={'verification_code': '123456'}
        )
        self.assertTrue(result.success)
```

## Support

For issues or questions:
1. Check the Django admin for notification logs
2. Review Celery task status
3. Check provider integration logs
4. Consult the codebase documentation in `docs/`
