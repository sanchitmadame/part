import watchtower
import logging
import boto3

LOG_GROUP_NAME = "django-rest-api-errors1"
LOG_STREAM_NAME = "drf-error-logs1"

class CloudWatchHandler(watchtower.CloudWatchLogHandler):
    def __init__(self, *args, **kwargs):
        kwargs['log_group'] = LOG_GROUP_NAME
        kwargs['stream_name'] = LOG_STREAM_NAME
        session = boto3.Session()
        logs_client = session.client('logs', region_name='ap-south-1')
        kwargs['boto3_client'] = logs_client
        super().__init__(*args, **kwargs)


