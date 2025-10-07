from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.db import transaction
import os
from apps.common.helpers.CloudWatch.formatters import CustomLogger

custom_logger = CustomLogger()

class Command(BaseCommand):
    help = "Load all fixtures in sorted order from a directory (with atomic transaction and logging)"

    def add_arguments(self, parser):
        parser.add_argument(
            '--dir',
            type=str,
            default="apps/common/fixtures",
            help="Directory to load fixtures from (default: apps/common/fixtures/)"
        )

    def handle(self, *args, **options):
        fixture_dir = options['dir']
        fixtures = sorted(f for f in os.listdir(fixture_dir) if f.endswith('.json'))
        loaded, failed = [], []

        self.stdout.write(self.style.NOTICE(f"Loading fixtures from: {fixture_dir}"))
        with transaction.atomic():
            for fixture in fixtures:
                fixture_path = os.path.join(fixture_dir, fixture)
                try:
                    call_command("loaddata", fixture_path)
                    self.stdout.write(self.style.SUCCESS(f"Loaded: {fixture}"))
                    loaded.append(fixture)
                except Exception as e:
                    self.stderr.write(self.style.ERROR(f"Failed: {fixture} — {e}"))
                    custom_logger.log_error(e, service_name="FixtureLoader", environment="development", extra={"fixture": fixture})
                    failed.append(fixture)
                    raise  # abort all if any fail
        self.stdout.write(self.style.SUCCESS(f"Loaded: {loaded}"))
        if failed:
            self.stderr.write(self.style.ERROR(f"Failed: {failed}"))
