import uuid
from django.db import models
from apps.common.models.common import TimestampedModel


class Status(models.TextChoices):
    ACTIVE = 'Active', 'Active'
    INACTIVE = 'Inactive', 'Inactive'
    ERROR_REGISTERING = 'Error_Registering', 'Error Registering'
    PENDING_VERIFICATION = 'Pending_Verification', 'Pending Verification'
    DISABLED_BY_SYSTEM = 'Disabled_By_System', 'Disabled By System'
    DISABLED_BY_EXTERNAL_SYSTEM = 'Disabled_By_External_System', 'Disabled By External System'


class SystemType(models.TextChoices):
    PMS = 'PMS', 'PMS'
    PAYMENT_GATEWAY = 'Payment_Gateway', 'Payment Gateway'
    KYC_PROVIDER = 'KYC_Provider', 'KYC Provider'
    CRM = 'CRM', 'CRM'
    OTHER = 'Other', 'Other'


class SyncOperation(models.TextChoices):
    PULL_FROM_EXTERNAL = 'Pull_From_External', 'Pull From External'
    PUSH_TO_EXTERNAL = 'Push_To_External', 'Push To External'
    PROCESS_WEBHOOK = 'Process_Webhook', 'Process Webhook'
    RECONCILE = 'Reconcile', 'Reconcile'


class ExternalSystemStatus(models.TextChoices):
        RECEIVED = 'Received', 'Received'
        PROCESSING = 'Processing', 'Processing'
        PROCESSED_SUCCESS = 'Processed_Success', 'Processed Success'
        PROCESSED_ERROR = 'Processed_Error', 'Processed Error'
        IGNORED = 'Ignored', 'Ignored'
        RETRYING = 'Retrying', 'Retrying'
        SIGNATURE_VERIFICATION_FAILED = 'Signature_Verification_Failed', 'Signature Verification Failed'

class ExternalSystem(TimestampedModel):
    """
    External_Systems iS 'Central registry for ALL external system integrations.'
    """

    id = models.AutoField(primary_key=True)
    system_uuid = models.UUIDField(unique=True, default=uuid.uuid4, editable=False, help_text="Public unique identifier for the system configuration.")
    system_name = models.CharField(max_length=100, unique=True, null=False, blank=False, help_text="e.g., 'Hostfully', 'Stripe', 'Veriff_KYC', 'Hubspot'")
    system_type = models.CharField(max_length=50, choices=SystemType.choices)
    adapter_name = models.CharField(max_length=100, unique=True, help_text="The unique key used to look up the correct software adapter in the registry, e.g., 'hostfully', 'stripe'")
    configuration_details = models.JSONField(
        blank=True, null=True,
        help_text="Encrypted API keys, secrets, URLs, preferences. MUST be encrypted at the application level before storage."
    )
    capabilities = models.JSONField(
        blank=True, null=True,
        help_text='e.g., {"supports_webhooks": true, "auth_type": "oauth2"}'
    )
    is_active = models.BooleanField(default=True, help_text="Whether this external system integration is currently active.")

    class Meta:
        verbose_name = "External System"
        verbose_name_plural = "External Systems"
        indexes = [
            models.Index(fields=['system_name']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return self.system_name




class ExternalSystemWebhookRegistration(TimestampedModel):
    """
    External_System_Webhook_Registrations IS 'Stores webhook subscriptions for ANY external system.

    """
    id = models.AutoField(primary_key=True)
    registration_uuid = models.UUIDField(unique=True, default=uuid.uuid4, editable=False,
                                         help_text="Public unique identifier for this webhook registration.")
    external_system = models.ForeignKey(ExternalSystem, on_delete=models.CASCADE, related_name="webhook_registrations")
    target_url = models.URLField(max_length=1024,
                                 help_text="Your platform's endpoint URL that the external system calls.")
    subscribed_events = models.JSONField(blank=True, null=True,
                                         help_text="Array of event types subscribed to, e.g., ['NEW_BOOKING', 'PROPERTY_UPDATE']")
    external_webhook_id = models.CharField(max_length=255, blank=True, null=True,
                                           help_text="The ID given by the external system for this specific registration.")
    secret_key_digest = models.CharField(max_length=255, blank=True, null=True,
                                         help_text="Hashed secret used for verifying webhook authenticity.")

    status = models.CharField(max_length=50, choices=Status.choices, default=Status.PENDING_VERIFICATION)
    last_validated_at = models.DateTimeField(blank=True, null=True,
                                             help_text="Timestamp when the webhook endpoint was last successfully validated.")
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.external_system.system_name} - {self.status}"

    class Meta:
        verbose_name = "External System Webhook Registration"
        verbose_name_plural = "External System Webhook Registrations"
        indexes = [
            models.Index(fields=['external_system']),
            models.Index(fields=['status']),
        ]



class ExternalSystemWebhookEvent(TimestampedModel):
    """
    External_System_Webhook_Events iS 'Logs ALL incoming webhook events from any source. A central mailroom.';
    """

    id = models.BigAutoField(primary_key=True)
    event_uuid = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    external_system = models.ForeignKey(
        'ExternalSystem',
        on_delete=models.CASCADE,
        related_name='webhook_events'
    )
    registration = models.ForeignKey(
        'ExternalSystemWebhookRegistration',
        on_delete=models.CASCADE,
        related_name='webhook_events'
    )
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)
    payload = models.JSONField()
    event_type_detected = models.CharField(max_length=100)
    status = models.CharField(max_length=50, choices=Status.choices, default=ExternalSystemStatus.RECEIVED, db_index=True)
    entity_reference_id = models.CharField(max_length=100)
    processing_notes = models.TextField(blank=True, null=True,
                                        help_text="Notes from the processing attempt, including error details.")
    processed_at = models.DateTimeField(blank=True, null=True,
                                        help_text="Timestamp when processing was completed or last attempted.")

    deduplication_key = models.CharField(max_length=255, blank=True, null=True, help_text="Unique key for idempotent webhook processing, generated based on event payload and system specifics.")
    is_signature_verified = models.BooleanField(blank=True, null=True)
    retry_count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "External System Webhook Event"
        verbose_name_plural = "External System Webhook Events"
        unique_together = [['external_system', 'deduplication_key']]
        indexes = [
            models.Index(fields=['status', 'received_at']),
        ]

    def __str__(self):
        return f"Event {self.event_uuid} ({self.event_type_detected})"



class SyncJob(TimestampedModel):
    """
    Sync_Jobs iS 'Defines ALL scheduled sync tasks (pull, push, reconcile) for any integration.
    """
    id = models.AutoField(primary_key=True)
    job_uuid = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    job_name = models.CharField(max_length=100, unique=True, null=False, blank=False)
    external_system = models.ForeignKey(
        'ExternalSystem',
        on_delete=models.CASCADE,
        related_name='sync_jobs'
    )
    job_type = models.CharField(max_length=100, null=False, blank=False)
    target_entity_type = models.CharField(max_length=255, null=False, blank=False)
    #Sync_Jobs.queue_name is 'Specifies the Celery queue for tasks from this job, allowing dedicated worker pools
    frequency_cron_expression = models.CharField(max_length=100, blank=True, null=True,
                                                 help_text="Cron expression for scheduled jobs.")
    queue_name = models.CharField(max_length=100, default='default',
                                  help_text="Specifies the Celery queue for tasks from this job, allowing dedicated worker pools.")

    is_active = models.BooleanField(default=True)
    default_parameters = models.JSONField(blank=True, null=True,
                                          help_text='e.g., {"modified_since_hours": 24, "batch_size": 100}')

    last_run_status = models.CharField(max_length=50, blank=True, null=True)
    last_successful_run_at = models.DateTimeField(blank=True, null=True)
    next_scheduled_run_at = models.DateTimeField(blank=True, null=True, db_index=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.job_name

    class Meta:
        verbose_name = "Sync Job"
        verbose_name_plural = "Sync Jobs"
        indexes = [
            models.Index(fields=['is_active', 'next_scheduled_run_at']),
        ]



class SyncJobExecution(TimestampedModel):
    """
    Sync_Job_Executions IS 'Logs every execution of any Sync_Job.
    """
    id = models.BigAutoField(primary_key=True)
    execution_uuid = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(
        'SyncJob',
        on_delete=models.CASCADE,
        related_name='executions'
    )
    triggered_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=50, null=False, blank=False)
    summary_notes = models.TextField(blank=True, null=True)
    error_details = models.TextField(blank=True, null=True)
    parameters_used = models.JSONField(blank=True, null=True)

    def __str__(self):
        return f"Execution {self.id} for {self.job.job_name} at {self.triggered_at}"

    class Meta:
        verbose_name = "Sync Job Execution"
        verbose_name_plural = "Sync Job Executions"
        ordering = ['-triggered_at']



class EntitySyncQueue(TimestampedModel):
    """
    Entity_Sync_Queue iS 'A generic queue for individual entities from ANY domain needing sync actions

    """
    SYNC_OPERATION_CHOICES = [
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('SYNC', 'Sync'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('RETRY', 'Retry'),
    ]

    id = models.BigAutoField(primary_key=True)
    queue_item_uuid = models.UUIDField(unique=True, default=uuid.uuid4, editable=False, help_text="Public unique identifier for this queue item.")
    entity_type = models.CharField(max_length=100, db_index=True, help_text="e.g., 'VrUnit', 'Payment', 'PayoutRequest'")
    local_entity_id = models.CharField(max_length=255, db_index=True, help_text="The UUID or ID of the local canonical entity.")
    external_system = models.ForeignKey(
        'ExternalSystem',
        on_delete=models.CASCADE,
        related_name='sync_queue_items'
    )
    sync_operation = models.CharField(max_length=50, choices=SyncOperation.choices)
    payload_to_process = models.JSONField(blank=True, null=True,
                                          help_text="Data needed: webhook data, data to push, context for pull.")
    priority = models.IntegerField(default=10, help_text="Lower number means higher priority.")
    status = models.CharField(
            max_length=50,
            choices=STATUS_CHOICES,
            default='PENDING'
        )
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=3)
    last_attempt_at = models.DateTimeField(blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    originating_webhook_event = models.ForeignKey(
        'ExternalSystemWebhookEvent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='generated_sync_items'
    )
    originating_job_execution = models.ForeignKey(
        'SyncJobExecution',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='generated_sync_items'
    )

    class Meta:
        verbose_name = "Entity Sync Queue Item"
        verbose_name_plural = "Entity Sync Queue"
        indexes = [
            models.Index(fields=['status', 'priority', 'created_at']),
        ]


    def __str__(self):
        return f"Sync {self.sync_operation} for {self.entity_type}/{self.local_entity_id}"





class AdapterLog(TimestampedModel):
    """
    Adapter_Logs iS 'Detailed logs for ANY adapter activity. Must not contain sensitive data.
    """
    LOG_LEVEL_CHOICES = [
        ('DEBUG', 'Debug'),
        ('INFO', 'Info'),
        ('WARNING', 'Warning'),
        ('ERROR', 'Error'),
        ('CRITICAL', 'Critical'),
    ]

    id = models.BigAutoField(primary_key=True, null=False, blank=False)
    log_uuid = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    external_system = models.ForeignKey(
        'ExternalSystem',
        on_delete=models.CASCADE,
        related_name='logs'
    )
    job_execution = models.ForeignKey(
        'SyncJobExecution',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logs'
    )
    queue_item = models.ForeignKey(
        'EntitySyncQueue',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logs'
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    log_level = models.CharField(max_length=20, default='INFO', db_index=True)
    action_description = models.TextField(null=True, blank=True)
    request_url = models.URLField(max_length=2048, blank=True, null=True)
    response_status_code = models.PositiveIntegerField(blank=True, null=True)
    duration_ms = models.PositiveIntegerField(blank=True, null=True,
                                              help_text="Duration of the API call or operation in milliseconds.")
    error_message = models.TextField(blank=True, null=True)
    correlation_id = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"Log for {self.external_system.system_name} at {self.timestamp}"

    class Meta:
        verbose_name = "Adapter Log"
        verbose_name_plural = "Adapter Logs"
        ordering = ['-timestamp']
