from __future__ import absolute_import, unicode_literals
import os
from celery import Celery

# Set the default Django settings module for Celery
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partment.settings.local_host')

app = Celery('partment')

# Use SQLite as broker for development if Redis is not available
try:
    from redis import Redis
    redis_client = Redis(host='localhost', port=6379, db=0)
    redis_client.ping()  # Test connection
except Exception as e:
    print("Redis not available, using SQLite broker for development")
    broker_url = 'sqla+sqlite:///celerydb.sqlite'
    result_backend = 'db+sqlite:///celeryresults.sqlite'
    app.conf.update(
        broker_url=broker_url,
        result_backend=result_backend,
        task_always_eager=True,  # Tasks will be executed immediately in development
        task_eager_propagates=True
    )

# Load task modules from all registered Django app configs.
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')

CELERY_TASK_QUEUES = {
    'default': {'exchange': 'default', 'routing_key': 'default'},
    'pms_sync': {'exchange': 'pms_sync', 'routing_key': 'pms_sync'},
    'payment_processing': {'exchange': 'payment_processing', 'routing_key': 'payment_processing'},
    'kyc_checks': {'exchange': 'kyc_checks', 'routing_key': 'kyc_checks'},
}
