import json
import boto3
from botocore.exceptions import ClientError
from typing import Dict

def get_django_secrets(env: str) -> Dict[str, str]:
    """
    Retrieve Django application secrets from AWS Secrets Manager.
    
    Args:
        env (str): Environment name - must be one of ['dev', 'stag', 'prod']
    
    Returns:
        dict: Dictionary containing all secrets for the specified environment
    
    Raises:
        ValueError: If invalid environment is provided
        ClientError: If AWS Secrets Manager access fails
        json.JSONDecodeError: If secret string is not valid JSON
        Exception: For other unexpected errors
    """
    # Environment configuration mapping
    ENV_CONFIG = {
        'dev': {
            'secret_name': 'dev/djangoapp/api',
            'region': 'eu-central-1'
        },
        'stag': {
            'secret_name': 'stg/djangoapp/api',
            'region': 'eu-central-1'
        },
        'prod': {
            'secret_name': 'prod/djangoapp/api',
            'region': 'eu-central-1'
        }
    }

    # Validate environment input
    if env not in ENV_CONFIG:
        raise ValueError(
            f"Invalid environment '{env}'. Must be one of: {list(ENV_CONFIG.keys())}"
        )

    try:
        # Initialize AWS Secrets Manager client
        session = boto3.session.Session()
        client = session.client(
            service_name='secretsmanager',
            region_name=ENV_CONFIG[env]['region']
        )

        # Retrieve secret from AWS
        response = client.get_secret_value(
            SecretId=ENV_CONFIG[env]['secret_name']
        )

        # Parse and return secrets
        return json.loads(response['SecretString'])

    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_msg = f"AWS Secrets Manager Error ({error_code}): {str(e)}"
        raise ClientError(error_msg) from e

    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(
            "Failed to parse secret JSON", 
            doc=e.doc, 
            pos=e.pos
        ) from e

    except Exception as e:
        raise Exception(
            f"Unexpected error retrieving secrets: {str(e)}"
        ) from e


# Alias for backward compatibility
secret = get_django_secrets