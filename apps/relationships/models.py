import uuid

from django.db import models
from apps.accounts.models import User


class RelationshipRole(models.Model):
    ROLE_CHOICES = [
        ('VIEW_ALL_BOOKING', 'Access to view all bookings'),
        ('BOOK_WITH_APPROVAL', 'Booking with super admin approval'),
        ('BOOK_WITHOUT_APPROVAL', 'Booking without super admin approval'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    relationship = models.ForeignKey(
        'RelationshipApp', 
        on_delete=models.CASCADE, 
        related_name='roles',
        help_text="The relationship_id of the RelationshipApp"
    )
    user_id = models.UUIDField(help_text="ID of the user who has been given this role")
    name = models.CharField(max_length=128, blank=True, null=True, help_text="Name of the family member")
    role = models.CharField(max_length=64, choices=ROLE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('relationship', 'user_id', 'role')
        db_table = 'relationship_role_table'
        verbose_name = "Relationship Role"
        verbose_name_plural = "Relationship Roles"

    def __str__(self):
        return f"{self.user_id} - {self.role} for {self.relationship}"


class RelationshipApp(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    relationship_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=128)
    email_address = models.EmailField(max_length=128)
    relationship = models.CharField(max_length=64)
    personal_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.relationship})"

    class Meta:
        verbose_name = "Relationship App Entry"
        verbose_name_plural = "Relationship App Entries"


class FamilyMemberBooking(models.Model):
    """Family member booking requests."""
    
    STATUS_CHOICES = [
        ('PENDING_APPROVAL', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('REJECTED', 'Rejected'),
    ]
    
    booking_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)  # Additional UUID field
    family_member = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='family_bookings')
    main_user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='received_family_bookings')
    relationship = models.ForeignKey('RelationshipApp', on_delete=models.CASCADE, related_name='bookings')
    
    property_id = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField()
    booking_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING_APPROVAL')
    requires_approval = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'relationship_familymember_booking'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Booking {self.booking_id} - {self.family_member.primary_email}"
