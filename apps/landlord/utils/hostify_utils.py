import asyncio
import time
import platform

import aiohttp
import requests
from django.conf import settings

from apps.landlord.models import LandlordBooking
from apps.landlord.serializers import LandlordBookingDetailSerializer, LandlordBookingSerializer


class HostifyUtils:

    HEADERS = {
        'Content-Type': 'application/json',
        'x-api-key': settings.HOSTIFY_SITE_ID,
        'x-site-id': settings.HOSTIFY_SITE_ID,  # add x-site-id header
    }

    @staticmethod
    def create_url(endpoint):
        endpoint = endpoint[1:] if endpoint.startswith('/') else endpoint

        return f'{settings.HOSTIFY_BASE_URL}/{endpoint}'

    @classmethod
    def get_properties(cls, page_number, page_size=10):
        response = {'data': None, 'status_code': 400, 'error': None}
        try:
            url = cls.create_url('/listings')

            params = {'page': page_number, 'per_page': page_size}

            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)
            data = hostify_response.json()
            response['status_code'] = hostify_response.status_code

            response['data'] = data

        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)

        return response

    @classmethod
    def get_property_details_by_id(cls, property_id):
        response = {'data': [], 'status_code': 400, 'error': None}
        try:
            url = cls.create_url(f'/listings/{property_id}')
            params = {}
            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)
            response['status_code'] = hostify_response.status_code
            response['data'] = hostify_response.json()
        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)

        return response

    @classmethod
    def get_property_details_by_ids(cls, property_ids, req_keys):
        response = {'data': [], 'status_code': 400, 'error': None}

        try:
            params = {}
            for property_id in property_ids:
                url = cls.create_url(f'/listings/{property_id}')

                hostify_response = requests.get(url, headers=cls.HEADERS, params=params)

                response['status_code'] = hostify_response.status_code
                resp_data = hostify_response.json()

                if hostify_response.status_code == 200:
                    property = resp_data['listing']
                    temp = {i: property.get(i, None) for i in req_keys}
                    response['data'].append(temp)
                else:
                    temp = {i: None for i in req_keys}
                    response['data'].append(temp)

        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)
        return response

    @classmethod
    def get_reservations_by_property_id(cls, hostify_property_id, page_number, page_size=10):
        response = {'data': [], 'status': 400, 'error': None}
        try:
            params = {'page': page_number, 'per_page': page_size}

            url = cls.create_url(f'reservations/?listing_id={hostify_property_id}')

            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)

            response['status'] = hostify_response.status_code

            resp_data = hostify_response.json()
            data = {}
            status_mapping = {
                "accepted": "Checked In",
                "timedout": "Cancelled",
                "expired": "Checked Out",
                "inquiry": "Upcoming",
                "denied": "Cancelled"
            }
            for reservation in resp_data['reservations']:
                reservation['final_status'] = status_mapping.get(reservation.get('status'), "Unknown")
                data[reservation['id']] = reservation
            response['data'] = data

        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)
        return response

    @classmethod
    def get_reservations_by_property_id_and_dates(cls, hostify_property_id, start_date, end_date):
        response = {'data': [], 'status_code': 400, 'error': None}
        try:
            params = {}

            url = cls.create_url(f'/reservations/?listing_id={hostify_property_id}&start_date={start_date}&end_date={end_date}')

            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)

            response['status_code'] = hostify_response.status_code

            response['data'] = hostify_response.json()

        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)
        return response

    @classmethod
    def get_reservations_by_dates(cls, start_date, end_date):
        response = {'data': [], 'status_code': 400, 'error': None}
        try:
            params = {}

            url = cls.create_url(
                f'/reservations/?start_date={start_date}&end_date={end_date}')

            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)
            response.update({'status_code': hostify_response.status_code, 'data': hostify_response.json()})
        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)
        return response

    @classmethod
    def get_reviews_by_reservation_id(cls, reservation_id):
        response = {'data': [], 'status_code': 400, 'error': None}
        try:
            params = {}
            url = cls.create_url(f'/reviews/?reservation_id={reservation_id}')

            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)

            response['status_code'] = hostify_response.status_code

            resp_data = hostify_response.json()

            response['data'] = resp_data['reviews']

        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)
        return response

    @classmethod
    def get_reviews_by_property_id(cls, property_id):
        response = {'data': [], 'status_code': 400, 'error': None}
        try:
            params = {}

            url = cls.create_url(f'/reviews/?listing_id={property_id}')

            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)

            response['status_code'] = hostify_response.status_code

            resp_data = hostify_response.json()

            response['data'] = resp_data['reviews']

        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)
        return response

    @classmethod
    def get_transactions_by_property_id(cls, property_id, page_number, page_size=10):
        response = {'data': [], 'status_code': 400, 'error': None}
        try:
            params = {'page': page_number, 'per_page': page_size}

            url = cls.create_url(f'/transactions/?listing_id={property_id}')
            print(url)
            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)

            response['status_code'] = hostify_response.status_code

            response['data'] = hostify_response.json()

        except (requests.exceptions.RequestException, Exception) as e:
            response['error'] = str(e)
        return response

    @classmethod
    def get_guest_ids_and_names(cls, guest_ids):
        try:
            url = cls.create_url('/guests')

            params = {}

            hostify_response = requests.get(url, headers=cls.HEADERS, params=params)

            resp_data = hostify_response.json()

            id_and_names = {}

            if hostify_response.status_code == 200:
                guests = resp_data['guests']
                guests = [] if not guests else guests

                for guest in guests:
                    if guest['id'] in guest_ids:
                        id_and_names[guest['id']] = guest['name']
            return hostify_response.status_code, 'success', id_and_names

        except (requests.exceptions.RequestException, Exception) as e:
            return 400, f'fail: {str(e)}', {}

    @staticmethod
    def get_reservations_by_user(user_id, detailed_resp=False):
        try:
            bookings = LandlordBooking.objects.filter(user_id=user_id)
            if detailed_resp:
                return 'success', LandlordBookingDetailSerializer(bookings, many=True).data
            else:
                return 'success', LandlordBookingSerializer(bookings, many=True).data
        except Exception as e:
            return str(e), []

    @classmethod
    def create_landlord_reservation(cls, **kwargs):
        try:
            req_fields = (
                'user_id', 'hostify_property_id', 'start_date', 'end_date', 'total_price', 'guests', 'source', 'name',
                'email', 'phone'
            )

            if not all([k in req_fields for k in kwargs]):
                raise Exception(f'fields required: {req_fields}')

            kwargs['listing_id'] = kwargs.pop('hostify_property_id')
            user_id = kwargs.pop('user_id')
            url = cls.create_url('/reservations')

            hostify_response = requests.post(url, headers=cls.HEADERS, json=kwargs)

            resp_data = hostify_response.json()

            if hostify_response.status_code == 200:
                reservation = resp_data['reservation']
                obj_data = {
                    'hostify_property_id': reservation['listing_id'],
                    'hostify_reservation_id': reservation['id'],
                    'user_id': user_id,
                    'status': 'Accepted',
                    'start_date': reservation['checkIn'],
                    'end_date': reservation['checkOut']
                }
                booking = LandlordBooking.objects.create(**obj_data)
                booking.hostify_response = resp_data
                booking.save()
                return hostify_response.status_code, 'success', booking
            else:
                return hostify_response.status_code, f'error: {resp_data["error"]}', None
        except (requests.exceptions.RequestException, Exception) as e:
            return 400, f'fail: {str(e)}', None


class AsyncHostifyUtils:

    HEADERS = {
        'Content-Type': 'application/json',
        'x-api-key': settings.HOSTIFY_SITE_ID,
        'x-site-id': settings.HOSTIFY_SITE_ID,  # add x-site-id header
    }

    @staticmethod
    def get_url(endpoint):
        endpoint = endpoint[1:] if endpoint.startswith('/') else endpoint
        return f'{settings.HOSTIFY_BASE_URL}/{endpoint}'

    @classmethod
    async def fetch_async(cls, url, session):
        async with session.get(url) as response:
            return await response.json(), response.status, response

    @classmethod
    async def _process_get_properties_by_ids(cls, property_ids):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for property_id in property_ids:
                task = asyncio.create_task(cls.fetch_async(cls.get_url(f"listings/{property_id}"), session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    def get_properties_by_ids(cls, property_ids, req_keys=[]):
        st = time.time()
        data = {'status': 400, 'data': {}, 'error': None}
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(cls._process_get_properties_by_ids(property_ids))

            if not response_data:
                data['status'] = 200

            for record in response_data:
                if record[1] == 200:
                    data['status'] = record[1]
                    listing = record[0]['listing']
                    if req_keys:
                        data['data'][listing['id']] = {i: listing.get(i) for i in req_keys}
                    else:
                        data['data'][listing['id']] = listing
        except Exception as e:
            data['error'] = str(e)

        et = time.time()
        print(f'time required: {et - st} sec(s)')
        return data

    @classmethod
    async def _process_reviews_by_reservation_ids(cls, reservation_ids):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for reservation_id in reservation_ids:
                task = asyncio.create_task(cls.fetch_async(cls.get_url(f"/reviews/?reservation_id={reservation_id}"), session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    def get_reviews_by_reservation_ids(cls, reservation_ids, req_keys=[]):
        st = time.time()
        data = {'status': 400, 'data': {}, 'error': None}
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(cls._process_reviews_by_reservation_ids(reservation_ids))

            for record in response_data:
                if record[1] == 200:
                    data['status'] = record[1]
                    reviews = record[0]['reviews']
                    review = reviews[0] if reviews else None
                    if review:
                        if req_keys:
                            data['data'][review['id']] = {i: review.get(i) for i in req_keys}
                        else:
                            data['data'][review['id']] = review
        except Exception as e:
            data['error'] = str(e)

        et = time.time()
        print(f'time required: {et - st} sec(s)')
        return data

    @classmethod
    async def _process_reviews_by_property_id(cls, property_ids):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for property_id in property_ids:
                task = asyncio.create_task(cls.fetch_async(cls.get_url(f"/reviews/?listing_id={property_id}"), session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    def get_reviews_by_property_id(cls, property_ids, req_keys=[]):
        st = time.time()
        data = {'status': 400, 'data': {}, 'error': None}
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(cls._process_reviews_by_property_id(property_ids))

            for record in response_data:
                if record[1] == 200:
                    data['status'] = record[1]
                    for review in record[0]['reviews']:
                        if req_keys:
                            data['data'][review['id']] = {i: review.get(i) for i in req_keys}
                        else:
                            data['data'][review['id']] = review
        except Exception as e:
            print(e)
            data['error'] = str(e)

        et = time.time()
        print(f'time required: {et - st} sec(s)')
        return data
