from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q

from .models import (
    UserProfileDetail, UserAddress, UserSpecialOccasion, UserPaymentMethod,
    UserPaymentMethodAssignment, UserVerification, UserDocument,
    UserNotificationPreference, UserFamilyMember
)


@admin.register(UserProfileDetail)
class UserProfileDetailAdmin(admin.ModelAdmin):
    """Admin for managing user profile details (PII data)."""
    
    list_display = [
        'profile_detail_id', 'user_email', 'display_name', 'full_name', 
        'preferred_language', 'preferred_currency', 'created_at'
    ]
    list_filter = [
        'preferred_language', 'preferred_currency', 'preferred_timezone', 
        'created_at', 'updated_at'
    ]
    search_fields = [
        'user__primary_email', 'first_name', 'last_name', 'display_name',
        'profile_detail_id'
    ]
    readonly_fields = [
        'profile_detail_id', 'user', 'created_at', 'updated_at',
        'addresses_display', 'payment_methods_display', 'verification_status'
    ]
    ordering = ['-created_at']
    
    fieldsets = (
        ('Identity', {
            'fields': ('profile_detail_id', 'user', 'first_name', 'middle_name', 'last_name', 'display_name')
        }),
        ('Personal Information', {
            'fields': ('date_of_birth', 'profile_picture_url', 'bio'),
            'classes': ('collapse',)
        }),
        ('Preferences', {
            'fields': ('preferred_language', 'preferred_timezone', 'preferred_currency')
        }),
        ('Related Data', {
            'fields': ('addresses_display', 'payment_methods_display', 'verification_status'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['export_profile_data', 'anonymize_profile_data']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def full_name(self, obj):
        """Display full name."""
        name_parts = [obj.first_name, obj.middle_name, obj.last_name]
        return ' '.join(filter(None, name_parts)) or "Not provided"
    full_name.short_description = "Full Name"
    
    def addresses_display(self, obj):
        """Display user addresses with links."""
        addresses = UserAddress.objects.filter(user=obj.user, deleted_at__isnull=True)
        if not addresses:
            return "No addresses"
        
        address_links = []
        for address in addresses:
            address_links.append(
                f'<a href="{reverse("admin:profiles_useraddress_change", args=[address.pk])}">'
                f'{address.address_type} - {address.city}, {address.country_code}</a>'
            )
        return mark_safe('<br>'.join(address_links))
    addresses_display.short_description = "Addresses"
    
    def payment_methods_display(self, obj):
        """Display user payment methods with links."""
        payment_methods = UserPaymentMethod.objects.filter(user=obj.user, deleted_at__isnull=True)
        if not payment_methods:
            return "No payment methods"
        
        method_links = []
        for method in payment_methods:
            method_links.append(
                f'<a href="{reverse("admin:profiles_userpaymentmethod_change", args=[method.pk])}">'
                f'{method.method_type} - {method.get_display_name()}</a>'
            )
        return mark_safe('<br>'.join(method_links))
    payment_methods_display.short_description = "Payment Methods"
    
    def verification_status(self, obj):
        """Display user verification status."""
        verification = UserVerification.objects.filter(user=obj.user).first()
        if not verification:
            return "Not started"
        
        status_color = {
            'VERIFIED': 'green',
            'PENDING_REVIEW': 'orange',
            'REJECTED': 'red',
            'NOT_STARTED': 'gray'
        }.get(verification.status, 'gray')
        
        return format_html(
            '<span style="color: {};">{}</span>',
            status_color,
            verification.status
        )
    verification_status.short_description = "Verification Status"
    
    def export_profile_data(self, request, queryset):
        """Admin action to export profile data (GDPR compliance)."""
        self.message_user(request, f'Profile data export initiated for {queryset.count()} users.')
    export_profile_data.short_description = "Export profile data (GDPR)"
    
    def anonymize_profile_data(self, request, queryset):
        """Admin action to anonymize profile data (GDPR compliance)."""
        self.message_user(request, f'Profile data anonymization initiated for {queryset.count()} users.')
    anonymize_profile_data.short_description = "Anonymize profile data (GDPR)"
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of profile data for GDPR compliance."""
        return False


@admin.register(UserAddress)
class UserAddressAdmin(admin.ModelAdmin):
    """Admin for managing user addresses."""
    
    list_display = [
        'address_id', 'user_email', 'address_type', 'recipient_name', 
        'city', 'country_code', 'is_primary'
    ]
    list_filter = ['address_type', 'country_code', 'created_at', 'updated_at']
    search_fields = [
        'user__primary_email', 'recipient_name', 'city', 'postal_code',
        'address_id'
    ]
    readonly_fields = ['address_id', 'user', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Address Information', {
            'fields': ('address_id', 'user', 'address_type', 'recipient_name')
        }),
        ('Address Details', {
            'fields': (
                'organization_name', 'street_address_1', 'street_address_2',
                'city', 'state_province_region', 'postal_code', 'country_code'
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_primary', 'export_address_data']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def is_primary(self, obj):
        """Check if this is the primary address."""
        return obj.address_type == 'PRIMARY'
    is_primary.boolean = True
    is_primary.short_description = "Primary"
    
    def mark_as_primary(self, request, queryset):
        """Admin action to mark addresses as primary."""
        for address in queryset:
            # Remove primary status from other addresses
            UserAddress.objects.filter(
                user=address.user, 
                address_type='PRIMARY'
            ).exclude(pk=address.pk).update(address_type='SECONDARY')
            
            # Mark this address as primary
            address.address_type = 'PRIMARY'
            address.save()
        
        self.message_user(request, f'{queryset.count()} addresses marked as primary.')
    mark_as_primary.short_description = "Mark as primary address"
    
    def export_address_data(self, request, queryset):
        """Admin action to export address data."""
        self.message_user(request, f'Address data export initiated for {queryset.count()} addresses.')
    export_address_data.short_description = "Export address data"


@admin.register(UserPaymentMethod)
class UserPaymentMethodAdmin(admin.ModelAdmin):
    """Admin for managing user payment methods (secure access)."""
    
    list_display = [
        'payment_method_id', 'user_email', 'method_type', 'purpose', 
        'status', 'display_name', 'created_at'
    ]
    list_filter = ['method_type', 'purpose', 'status', 'created_at', 'updated_at']
    search_fields = [
        'user__primary_email', 'payment_method_id', 'cardholder_name',
        'account_holder_name'
    ]
    readonly_fields = [
        'payment_method_id', 'user', 'created_at', 'updated_at',
        'encrypted_details_display'
    ]
    ordering = ['-created_at']
    
    fieldsets = (
        ('Method Information', {
            'fields': ('payment_method_id', 'user', 'method_type', 'purpose', 'status')
        }),
        ('Payment Processor', {
            'fields': ('payment_processor', 'processor_token'),
            'classes': ('collapse',)
        }),
        ('Card Information', {
            'fields': ('card_brand', 'card_last4', 'card_expiry_month', 'card_expiry_year', 'cardholder_name'),
            'classes': ('collapse',)
        }),
        ('Bank Information', {
            'fields': (
                'bank_name', 'account_holder_name', 'account_number_last4',
                'account_iban_masked', 'account_routing_number_masked',
                'account_country_code', 'account_currency_code'
            ),
            'classes': ('collapse',)
        }),
        ('Digital Wallet', {
            'fields': ('wallet_provider', 'wallet_identifier'),
            'classes': ('collapse',)
        }),
        ('Security', {
            'fields': ('encrypted_details_display',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['activate_methods', 'deactivate_methods', 'export_payment_data']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def display_name(self, obj):
        """Display a safe name for the payment method."""
        if obj.method_type == 'CARD':
            return f"{obj.card_brand} ****{obj.card_last4}"
        elif obj.method_type == 'BANK_ACCOUNT':
            return f"{obj.bank_name} ****{obj.account_number_last4}"
        elif obj.method_type == 'DIGITAL_WALLET':
            return f"{obj.wallet_provider} Wallet"
        return obj.method_type
    display_name.short_description = "Display Name"
    
    def encrypted_details_display(self, obj):
        """Display encrypted details warning."""
        if obj.encrypted_bank_details:
            return "⚠️ Encrypted bank details stored (requires decryption key)"
        return "No encrypted details"
    encrypted_details_display.short_description = "Encrypted Details"
    
    def activate_methods(self, request, queryset):
        """Admin action to activate payment methods."""
        updated = queryset.update(status='ACTIVE')
        self.message_user(request, f'{updated} payment methods have been activated.')
    activate_methods.short_description = "Activate selected payment methods"
    
    def deactivate_methods(self, request, queryset):
        """Admin action to deactivate payment methods."""
        updated = queryset.update(status='INACTIVE')
        self.message_user(request, f'{updated} payment methods have been deactivated.')
    deactivate_methods.short_description = "Deactivate selected payment methods"
    
    def export_payment_data(self, request, queryset):
        """Admin action to export payment data (PCI compliance)."""
        self.message_user(request, f'Payment data export initiated for {queryset.count()} methods.')
    export_payment_data.short_description = "Export payment data (PCI)"
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of payment methods for compliance."""
        return False


@admin.register(UserPaymentMethodAssignment)
class UserPaymentMethodAssignmentAdmin(admin.ModelAdmin):
    """Admin for managing payment method assignments."""
    
    list_display = [
        'assignment_id', 'user_email', 'payment_method_display', 
        'context_type', 'context_value', 'purpose', 'is_default'
    ]
    list_filter = ['context_type', 'purpose', 'is_default_in_context']
    search_fields = ['user__primary_email', 'assignment_id']
    readonly_fields = ['assignment_id', 'user', 'payment_method']
    ordering = ['-assignment_id']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def payment_method_display(self, obj):
        """Display payment method information."""
        return f"{obj.payment_method.method_type} - {obj.payment_method.get_display_name()}"
    payment_method_display.short_description = "Payment Method"
    
    def is_default(self, obj):
        return obj.is_default_in_context
    is_default.boolean = True
    is_default.short_description = "Default"


@admin.register(UserVerification)
class UserVerificationAdmin(admin.ModelAdmin):
    """Admin for managing user verification (KYC/KYB)."""
    
    list_display = [
        'verification_id', 'user_email', 'verification_type', 'status',
        'country_context', 'verified_at', 'created_at'
    ]
    list_filter = ['verification_type', 'status', 'country_context', 'created_at']
    search_fields = ['user__primary_email', 'verification_id', 'vendor_reference_id']
    readonly_fields = [
        'verification_id', 'user', 'created_at', 'updated_at',
        'documents_display'
    ]
    ordering = ['-created_at']
    
    fieldsets = (
        ('Verification Information', {
            'fields': ('verification_id', 'user', 'verification_type', 'status')
        }),
        ('Verification Details', {
            'fields': ('vendor_reference_id', 'country_context', 'verified_at', 'last_checked_at')
        }),
        ('Rejection Information', {
            'fields': ('rejected_reason',),
            'classes': ('collapse',)
        }),
        ('Related Documents', {
            'fields': ('documents_display',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['approve_verifications', 'reject_verifications', 'mark_for_review']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def documents_display(self, obj):
        """Display related documents."""
        documents = UserDocument.objects.filter(
            related_verification=obj,
            deleted_at__isnull=True
        )
        if not documents:
            return "No documents"
        
        doc_links = []
        for doc in documents:
            doc_links.append(
                f'<a href="{reverse("admin:profiles_userdocument_change", args=[doc.pk])}">'
                f'{doc.document_type} - {doc.status}</a>'
            )
        return mark_safe('<br>'.join(doc_links))
    documents_display.short_description = "Documents"
    
    def approve_verifications(self, request, queryset):
        """Admin action to approve verifications."""
        updated = queryset.update(
            status='VERIFIED',
            verified_at=timezone.now()
        )
        self.message_user(request, f'{updated} verifications have been approved.')
    approve_verifications.short_description = "Approve selected verifications"
    
    def reject_verifications(self, request, queryset):
        """Admin action to reject verifications."""
        updated = queryset.update(status='REJECTED')
        self.message_user(request, f'{updated} verifications have been rejected.')
    reject_verifications.short_description = "Reject selected verifications"
    
    def mark_for_review(self, request, queryset):
        """Admin action to mark verifications for review."""
        updated = queryset.update(status='PENDING_REVIEW')
        self.message_user(request, f'{updated} verifications have been marked for review.')
    mark_for_review.short_description = "Mark for review"


@admin.register(UserDocument)
class UserDocumentAdmin(admin.ModelAdmin):
    """Admin for managing user documents (KYC proofs, etc.)."""
    
    list_display = [
        'document_id', 'user_email', 'document_type', 'file_name',
        'status', 'upload_timestamp', 'verification_timestamp'
    ]
    list_filter = ['document_type', 'status', 'storage_provider', 'upload_timestamp']
    search_fields = [
        'user__primary_email', 'document_id', 'file_name', 'storage_reference'
    ]
    readonly_fields = [
        'document_id', 'user', 'upload_timestamp', 'verification_timestamp',
        'storage_reference_display'
    ]
    ordering = ['-upload_timestamp']
    
    fieldsets = (
        ('Document Information', {
            'fields': ('document_id', 'user', 'document_type', 'file_name')
        }),
        ('File Details', {
            'fields': ('mime_type', 'file_size_bytes', 'storage_provider')
        }),
        ('Storage', {
            'fields': ('storage_reference_display',),
            'classes': ('collapse',)
        }),
        ('Status & Verification', {
            'fields': ('status', 'country_context', 'verification_timestamp', 'expiry_date')
        }),
        ('Metadata', {
            'fields': ('metadata', 'related_verification'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('upload_timestamp',),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['approve_documents', 'reject_documents', 'mark_for_review']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def storage_reference_display(self, obj):
        """Display storage reference safely."""
        if obj.storage_reference:
            return f"🔒 Secure storage: {obj.storage_reference[:50]}..."
        return "No storage reference"
    storage_reference_display.short_description = "Storage Reference"
    
    def approve_documents(self, request, queryset):
        """Admin action to approve documents."""
        updated = queryset.update(
            status='VERIFIED',
            verification_timestamp=timezone.now()
        )
        self.message_user(request, f'{updated} documents have been approved.')
    approve_documents.short_description = "Approve selected documents"
    
    def reject_documents(self, request, queryset):
        """Admin action to reject documents."""
        updated = queryset.update(status='REJECTED')
        self.message_user(request, f'{updated} documents have been rejected.')
    reject_documents.short_description = "Reject selected documents"
    
    def mark_for_review(self, request, queryset):
        """Admin action to mark documents for review."""
        updated = queryset.update(status='PENDING_VERIFICATION')
        self.message_user(request, f'{updated} documents have been marked for review.')
    mark_for_review.short_description = "Mark for review"


@admin.register(UserSpecialOccasion)
class UserSpecialOccasionAdmin(admin.ModelAdmin):
    """Admin for managing user special occasions."""
    
    list_display = [
        'occasion_id', 'user_email', 'occasion_type', 'relation',
        'related_person_name', 'occasion_date', 'created_at'
    ]
    list_filter = ['occasion_type', 'relation', 'occasion_date', 'created_at']
    search_fields = [
        'user__primary_email', 'related_person_name', 'occasion_id'
    ]
    readonly_fields = ['occasion_id', 'user', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"


@admin.register(UserNotificationPreference)
class UserNotificationPreferenceAdmin(admin.ModelAdmin):
    """Admin for managing user notification preferences."""
    
    list_display = [
        'preference_id', 'user_email', 'notification_type', 'channel',
        'is_enabled', 'created_at'
    ]
    list_filter = ['notification_type', 'channel', 'is_enabled', 'created_at']
    search_fields = ['user__primary_email', 'notification_type']
    readonly_fields = ['preference_id', 'user', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"


@admin.register(UserFamilyMember)
class FamilyMemberAdmin(admin.ModelAdmin):
    """Admin for managing family member relationships."""
    
    list_display = [
        'family_member_id', 'user_email', 'family_member_email', 
        'relationship_type', 'status', 'invited_at'
    ]
    list_filter = ['status', 'relationship_type', 'invited_at']
    search_fields = [
        'user__primary_email', 'family_member_user__primary_email', 
        'family_member_id'
    ]
    readonly_fields = ['family_member_id', 'invited_at', 'permissions_summary']
    ordering = ['-invited_at']
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "Primary User"
    
    def family_member_email(self, obj):
        return obj.family_member_user.primary_email
    family_member_email.short_description = "Family Member"
    
    def permissions_summary(self, obj):
        if obj.permissions:
            return ', '.join(obj.permissions) if isinstance(obj.permissions, list) else str(obj.permissions)
        return "No permissions"
    permissions_summary.short_description = "Permissions"
