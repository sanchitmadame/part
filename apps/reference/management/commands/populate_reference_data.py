import logging

from django.core.management.base import BaseCommand

from apps.reference.models import AddressType
from apps.reference.lookups import (
    ConsentType,
    Country,
    Currency,
    NotificationType,
    Persona,
    Profile,
)

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Populate reference tables with initial data."

    def handle(self, *args, **options):
        logger.info("Starting reference data population")
        try:
            logger.info("Populating personas")
            Persona.objects.update_or_create(
                persona_id="SELLER",
                defaults={
                    "display_name": "Seller",
                    "description": "Users selling properties or shares",
                },
            )
            Persona.objects.update_or_create(
                persona_id="OWNER",
                defaults={
                    "display_name": "Owner",
                    "description": "Users owning properties, shares, or listing rentals",
                },
            )
            Persona.objects.update_or_create(
                persona_id="RENTER",
                defaults={
                    "display_name": "Renter",
                    "description": "Users booking short-term rentals",
                },
            )

            logger.info("Populating profiles")
            Profile.objects.update_or_create(
                profile_id="BROKER",
                defaults={
                    "persona_id": "SELLER",
                    "display_name": "Real Estate Broker",
                    "description": "Licensed brokers listing properties",
                },
            )
            Profile.objects.update_or_create(
                profile_id="DEVELOPER",
                defaults={
                    "persona_id": "SELLER",
                    "display_name": "Property Developer",
                    "description": "Developers listing new projects",
                },
            )
            Profile.objects.update_or_create(
                profile_id="INDIVIDUAL_SELLER",
                defaults={
                    "persona_id": "SELLER",
                    "display_name": "Individual Seller",
                    "description": "Individuals selling their own property/shares",
                },
            )
            Profile.objects.update_or_create(
                profile_id="CO_OWNER",
                defaults={
                    "persona_id": "OWNER",
                    "display_name": "Co-Owner Customer",
                    "description": "Customers who have bought into co-ownership",
                },
            )
            Profile.objects.update_or_create(
                profile_id="FRACTIONAL_INVESTOR",
                defaults={
                    "persona_id": "OWNER",
                    "display_name": "Fractional Investor Customer",
                    "description": "Customers holding fractional shares",
                },
            )
            Profile.objects.update_or_create(
                profile_id="LANDLORD",
                defaults={
                    "persona_id": "OWNER",
                    "display_name": "Landlord Partner",
                    "description": "Partners listing properties on the rental marketplace",
                },
            )
            Profile.objects.update_or_create(
                profile_id="RENTER_CUSTOMER",
                defaults={
                    "persona_id": "RENTER",
                    "display_name": "Renter / Guest",
                    "description": "Users searching and booking vacation rentals",
                },
            )

            logger.info("Populating address types")
            AddressType.objects.update_or_create(
                code="PRIMARY", defaults={"description": "Primary residence"}
            )
            AddressType.objects.update_or_create(
                code="BILLING", defaults={"description": "Billing address"}
            )
            AddressType.objects.update_or_create(
                code="SHIPPING", defaults={"description": "Shipping address"}
            )
            AddressType.objects.update_or_create(
                code="PROPERTY", defaults={"description": "Property address"}
            )
            AddressType.objects.update_or_create(
                code="BUSINESS_REGISTERED",
                defaults={"description": "Business registered address"},
            )
            AddressType.objects.update_or_create(
                code="BUSINESS_OPERATING",
                defaults={"description": "Business operating address"},
            )

            logger.info("Populating countries and currencies")
            Country.objects.update_or_create(code="IN", defaults={"name": "India"})
            Country.objects.update_or_create(
                code="US", defaults={"name": "United States"}
            )
            Country.objects.update_or_create(
                code="GB", defaults={"name": "United Kingdom"}
            )
            Country.objects.update_or_create(
                code="NL", defaults={"name": "Netherlands"}
            )
            Currency.objects.update_or_create(
                code="INR", defaults={"name": "Indian Rupee", "symbol": "₹"}
            )
            Currency.objects.update_or_create(
                code="USD", defaults={"name": "US Dollar", "symbol": "$"}
            )
            Currency.objects.update_or_create(
                code="GBP", defaults={"name": "Pound Sterling", "symbol": "£"}
            )
            Currency.objects.update_or_create(
                code="EUR", defaults={"name": "Euro", "symbol": "€"}
            )

            logger.info("Populating notification types")
            NotificationType.objects.update_or_create(
                code="NEW_LISTING_ALERT",
                defaults={"description": "Alert for new property listings"},
            )
            NotificationType.objects.update_or_create(
                code="BOOKING_CONFIRMATION",
                defaults={"description": "Booking confirmation"},
            )
            NotificationType.objects.update_or_create(
                code="PAYMENT_RECEIVED", defaults={"description": "Payment received"}
            )
            NotificationType.objects.update_or_create(
                code="MARKETING_EMAIL",
                defaults={"description": "Marketing and promotional emails"},
            )

            logger.info("Populating consent types")
            ConsentType.objects.update_or_create(
                code="TERMS_OF_SERVICE", defaults={"description": "Terms of Service"}
            )
            ConsentType.objects.update_or_create(
                code="PRIVACY_POLICY", defaults={"description": "Privacy Policy"}
            )
            ConsentType.objects.update_or_create(
                code="MARKETING_EMAIL",
                defaults={"description": "Consent to receive marketing emails"},
            )

            self.stdout.write(self.style.SUCCESS("Reference tables populated."))
            logger.info("Reference data population completed successfully")
        except Exception:
            logger.error("Error populating reference data", exc_info=True)
            raise
