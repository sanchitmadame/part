from django.core.management.base import BaseCommand

from apps.reference.models.persona import Persona


class Command(BaseCommand):
    help = "Seed predefined Personas and Role Profiles into the database"

    def handle(self, *args, **kwargs):
        personas = [
            ("OWNER", "OWNER", "Users owning properties or shares"),
            ("RENTER", "RENTER", "Users booking short-term rentals"),
            ("SELLER", "SELLER", "Users selling properties or shares"),
        ]

        # Clean up any duplicate Persona entries (case-insensitive matches)
        for code, name, desc in personas:
            entries = Persona.objects.filter(name__iexact=code)
            if entries.count() > 1:
                # Prefer exact uppercase match if present
                exact = entries.filter(name=code).first()
                keep = exact or entries.first()
                # Delete all other duplicates
                for dup in entries.exclude(pk=keep.pk):
                    dup.delete()
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Removed duplicate Persona entries for '{code}'"
                    )
                )
            elif entries.count() == 1:
                p = entries.first()
                if p.name != code:
                    # Normalize name to uppercase
                    p.name = code
                    p.description = desc
                    p.save()
                    self.stdout.write(
                        self.style.SUCCESS(f"Normalized Persona name to '{code}'")
                    )

        persona_map = {}
        for code, name, desc in personas:
            persona, created = Persona.objects.get_or_create(
                name=name, defaults={"description": desc}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created Persona: {name}"))
            else:
                self.stdout.write(f"Persona already exists: {name}")
            persona_map[code] = persona

        profiles = [
            (
                "LANDLORD",
                "OWNER",
                "Landlord Partner",
                "primary",
                "Partners listing properties",
            ),
            (
                "FRACTIONAL_INVESTOR",
                "OWNER",
                "Fractional Investor",
                "investor",
                "Holds property shares",
            ),
            ("CO_OWNER", "OWNER", "Co-Owner", "owner", "Shared property owners"),
            (
                "RENTER_CUSTOMER",
                "RENTER",
                "Renter",
                "customer",
                "Guest user for rentals",
            ),
            ("BROKER", "SELLER", "Real Estate Broker", "agent", "Licensed broker"),
            (
                "DEVELOPER",
                "SELLER",
                "Developer",
                "partner",
                "Lists new developments",
            ),
            (
                "INDIVIDUAL_SELLER",
                "SELLER",
                "Individual Seller",
                "individual",
                "Sells personal property",
            ),
        ]

        for profile_id, persona_code, name, role_type, description in profiles:
            profile, created = Profile.objects.get_or_create(
                id=profile_id,
                defaults={
                    "name": name,
                    "persona": persona_map[persona_code],
                    "role_type": role_type,
                    "description": description,
                },
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created Profile: {profile_id}"))
            else:
                self.stdout.write(f"Profile already exists: {profile_id}")

        self.stdout.write(
            self.style.SUCCESS(
                "✅ Seeded Personas and Role Profiles with descriptions."
            )
        )
