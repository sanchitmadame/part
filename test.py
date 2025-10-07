import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), 'apps'))

CUSTOM_APPS = [
    "master",
    "properties",
    "booking",
    "users",
    "emails",
    "referral",
    "billing",
    "common_api",
    "swap_booking",
    "forex",
    "payments",
    "marketplace",
    "permission_and_roles",
    "destinations",
    "rental_property_mapping",
    "landlord",
    "investor",
    "new_investor",
    "common_dashboard",
    "booking_engine",
    "rental",
    "payment_gateway",
    "accounts",
    "profiles",
    "relationships",
    "consents",
    "audit",
    "reference",
    "common",
    "pms"
]

deleted_files = []

for app in CUSTOM_APPS:
    migrations_path = os.path.join(BASE_DIR, app, "migrations")
    if os.path.isdir(migrations_path):
        for fname in os.listdir(migrations_path):
            if fname != "__init__.py" and (fname.endswith(".py") or fname.endswith(".pyc")):
                full_path = os.path.join(migrations_path, fname)
                try:
                    os.remove(full_path)
                    deleted_files.append(full_path)
                except Exception as e:
                    print(f"Failed to delete {full_path}: {e}")

print(f"\n✅ Deleted {len(deleted_files)} migration files:")
for f in deleted_files:
    print(f" - {f}")
