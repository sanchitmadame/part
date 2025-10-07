from django.apps import AppConfig
import sys

class BookingEngineConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.booking_engine'

    def ready(self):
        if any(cmd in sys.argv for cmd in ['runserver', 'celery', 'beat', 'worker']):
            self.setup_periodic_task()

    def setup_periodic_task(self):
        import json
        from django.utils.timezone import now
        from django_celery_beat.models import PeriodicTask, CrontabSchedule
        from django.db.utils import OperationalError, ProgrammingError
        from django.core.exceptions import MultipleObjectsReturned

        try:
            # Avoid MultipleObjectsReturned by using filter().first()
            schedule = (
                CrontabSchedule.objects
                .filter(
                    minute='0',      # top of the hour
                    hour='*',        # every hour
                    day_of_week='*',
                    day_of_month='*',
                    month_of_year='*',
                    timezone='UTC',
                )
                .order_by('id')
                .first()
            )

            if not schedule:
                schedule = CrontabSchedule.objects.create(
                    minute='0',
                    hour='*',
                    day_of_week='*',
                    day_of_month='*',
                    month_of_year='*',
                    timezone='UTC',
                )

            task_name = 'Get Data From PMS Hostifully'
            task_path = 'apps.booking_engine.tasks.hit_api_at_midnight'

            PeriodicTask.objects.update_or_create(
                name=task_name,
                defaults={
                    'crontab': schedule,
                    'task': task_path,
                    'enabled': True,
                    'start_time': now(),
                    'kwargs': json.dumps({}),
                }
            )
        except (OperationalError, ProgrammingError, MultipleObjectsReturned):
            pass  # happens during migration
