import requests
import json
import uuid
from django.conf import settings

from partment.settings.secret import secret

env_name = settings.SET_ENV

if env_name != 'local_host':
    secret_data = secret(env=env_name)


def get_pixel_secret_key(total_amount, billing_data, currency):
    unique_ref = str(uuid.uuid4())

    # {'amount': ['You are passing Transaction Amount in an invalid format.
    # The amount parameter should be provided as an integer representing the decimal units of the currency.
    # Example: Pass 100 for EGP 1 / AED 1 / PKR 1 / SAR 1, Pass 1000 for OMR 1.']}
    if str(currency).upper() == 'OMR':
        amount = int(total_amount * 1000)
    else:
        amount = int(total_amount * 100)

    payload = json.dumps({
        "amount": amount,
        "currency": currency,
        "payment_methods": [5040422],
        "items": [],
        "billing_data": billing_data,
        "extras": {
            "ee": 22
        },
        "special_reference": unique_ref,
        "expiration": 3600,
        "notification_url": secret_data['NOTIFY_URL'],
        "redirection_url": secret_data['RETURN_URL'],
    })

    headers = {
        'Authorization': f"Token {secret_data['SCRETE_KEY']}",
        'Content-Type': 'application/json'
    }

    response = requests.request("POST", secret_data['INTENTION_URL'], headers=headers, data=payload)

    if response.status_code == 201:
        return response.json()['client_secret'], response.json()['payment_keys'][0]['order_id']
    else:
        return None, None
