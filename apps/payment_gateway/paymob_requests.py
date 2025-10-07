import requests
import json

from django.conf import settings

from partment.settings.secret import secret


env_name = settings.SET_ENV

if env_name != 'local_host':
    secret_data = secret(env=env_name)



def paymob_request():
    url = secret_data['PAYMOB_TOKEN_URL']
    payload = json.dumps({
        "api_key": secret_data['PAYMOB_API_KEY']
    })
    headers = {
        'Content-Type': 'application/json'
    }

    response = requests.request("POST", url, headers=headers, data=payload)

    if response.status_code == 201:
        auth_token = response.json().get("token")
        return auth_token
    else:
        return None  # or raise an error


def get_order_id(auth_token, total_amount, currency):
    order_url = secret_data['PAYMOB_ORDER_URL']

    order_payload = {
        "auth_token": auth_token,
        "delivery_needed": False,
        "amount_cents": int(total_amount * 100),
        "currency": currency,
        "items": []  # option ,you can add property object here
    }

    order_response = requests.post(order_url, json=order_payload)
    order_id = order_response.json()["id"]
    if order_id:
        return order_id
    else:
        return None


def get_payment_token(total_amount, billing_data, currency):
    auth_token = paymob_request()
    order_id = get_order_id(auth_token, total_amount, currency)
    payment_key_url = secret_data['PAYMOB_PAYMENT_KEY_URL']

    payment_key_payload = {
        "auth_token": auth_token,
        "amount_cents": int(total_amount * 100),
        "expiration": 3600,
        "order_id": order_id,
        "billing_data": billing_data,
        "currency": currency,
        "integration_id": secret_data['INTEGRATION_ID']  # Get this from Paymob dashboard
    }

    payment_key_response = requests.post(payment_key_url, json=payment_key_payload)

    if payment_key_response.status_code == 201:
        payment_token = payment_key_response.json()["token"]
        return payment_token, order_id
    else:
        raise Exception(payment_key_response.text)
