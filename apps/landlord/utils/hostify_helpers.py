import calendar
import datetime

from apps.landlord.models import MapRentalProperty, LandlordBooking
from apps.landlord.serializers import LandlordBookingSerializer
from apps.landlord.utils.hostify_utils import HostifyUtils


class LandlordDashboardHelper:

    MONTHS_DICT = {
        1: 'january', 2: 'february', 3: 'march', 4: 'april', 5: 'may', 6: 'june', 7: 'july',
        8: 'august', 9: 'september', 10: 'october', 11: 'november', 12: 'december'
    }

    @classmethod
    def get_property_performance(cls, user_id, month, year):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}

        data = {
            "total_properties": 0,
            "total_monthly_revenue": {"amount": 0.0, "percent": 0.0},
            "average_daily_rate": {"amount": 0.0, "percent": 0.0},
            "occupancy_rate": {"amount": 0.0, "percent": 0.0},
        }

        try:
            start_date, end_date = f'{year}-{month}-1', f'{year}-{month}-{calendar.monthrange(year, month)[1]}'

            hostify_property_ids = MapRentalProperty.objects.filter(user_id=user_id).values_list('hostify_property_id', flat=True)
            data['total_properties'] = len(hostify_property_ids)

            hostify_response = HostifyUtils.get_reservations_by_dates(start_date=start_date, end_date=end_date)

            resp_payload['status_code'] = hostify_response['status_code']

            if hostify_response['status_code'] == 200:
                hostify_data = hostify_response['data']
                for i in hostify_data.get('reservations', []):
                    if i['listing_id'] in hostify_property_ids:
                        data['total_monthly_revenue']['amount'] += i['owner_revenue'] if i['owner_revenue'] else 0

                total_count = 1 if len(hostify_property_ids) == 0 else len(hostify_property_ids)

                # formatting float value
                data['total_monthly_revenue']['amount'] = float('%.2f' % data['total_monthly_revenue']['amount'])

                # calculating average_daily_rate amount
                data['average_daily_rate']['amount'] = float('%.2f' % (data['total_monthly_revenue']['amount'] / total_count))

        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data

        return resp_payload

    @classmethod
    def get_upcoming_monthly_payout(cls, user_id):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}
        data = {
            "upcomming_monthly_payout": {"amount": 0, "date": "01-january-1900", "last_sync": "01-january-1900"},
            "total_monthly_revenue": 0,
            "operating_expenses": 0
        }
        try:
            # add business logic related to upcomming monthly payout calculations....
            pass
        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_monthly_payout_by_year(cls, user_id, year):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}

        data = {
            "total": 0,
            "january": 0,
            "february": 0,
            "march": 0,
            "april": 0,
            "may": 0,
            "june": 0,
            "july": 0,
            "august": 0,
            "september": 0,
            "october": 0,
            "november": 0,
            "december": 0,
        }
        try:
            hostify_property_ids = MapRentalProperty.objects.filter(user_id=user_id).values_list('hostify_property_id', flat=True)

            start_date, end_date = f'{year}-1-1', f'{year}-12-31'

            hostify_response = HostifyUtils.get_reservations_by_dates(start_date=start_date, end_date=end_date)

            resp_payload['status_code'] = hostify_response['status_code']

            temp = []

            if hostify_response['status_code'] == 200:
                hostify_data = hostify_response['data']
                for i in hostify_data.get('reservations', []):
                    if i['listing_id'] in hostify_property_ids:
                        temp.append(i)

            for reservation in temp:
                month = int(reservation['checkIn'].split('-')[2])
                payout_price = reservation['payout_price']
                payout_price = 0 if payout_price is None else payout_price
                data['total'] += payout_price
                data[cls.MONTHS_DICT[month]] += payout_price

        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data

        return resp_payload

    @classmethod
    def get_monthly_revenue_by_year(cls, user_id, year):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}

        data = {
            "total": 0,
            "january": {'total_revenue': 0, 'operating_expenditure': 0},
            "february": {'total_revenue': 0, 'operating_expenditure': 0},
            "march": {'total_revenue': 0, 'operating_expenditure': 0},
            "april": {'total_revenue': 0, 'operating_expenditure': 0},
            "may": {'total_revenue': 0, 'operating_expenditure': 0},
            "june": {'total_revenue': 0, 'operating_expenditure': 0},
            "july": {'total_revenue': 0, 'operating_expenditure': 0},
            "august": {'total_revenue': 0, 'operating_expenditure': 0},
            "september": {'total_revenue': 0, 'operating_expenditure': 0},
            "october": {'total_revenue': 0, 'operating_expenditure': 0},
            "november": {'total_revenue': 0, 'operating_expenditure': 0},
            "december": {'total_revenue': 0, 'operating_expenditure': 0},
        }

        try:
            start_date, end_date = f'{year}-1-1', f'{year}-12-31'

            hostify_property_ids = MapRentalProperty.objects.filter(user_id=user_id).values_list('hostify_property_id', flat=True)

            hostify_response = HostifyUtils.get_reservations_by_dates(start_date=start_date, end_date=end_date)

            resp_payload['status_code'] = hostify_response['status_code']

            temp = []

            if hostify_response['status_code'] == 200:
                hostify_data = hostify_response['data']
                for i in hostify_data.get('reservations', []):
                    if i['listing_id'] in hostify_property_ids:
                        temp.append(i)

            for reservation in temp:
                month = int(reservation['checkIn'].split('-')[2])

                data['total'] += reservation['revenue']

                data[cls.MONTHS_DICT[month]]['total_revenue'] += reservation['revenue']

                # fetching expenditure keys data into a list
                l = [reservation.get(j, 0) for j in ('tax_amount', 'cleaning_fee', 'channel_commission', 'service_charge', 'transaction_fee')]

                # converting None to 0
                l = list(map(lambda x: 0 if x is None else x, l))

                # make sum of all expenditure values and assign to respective month's operating_expenditure
                data[cls.MONTHS_DICT[month]]['operating_expenditure'] = sum(l)

        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data

        return resp_payload

    @classmethod
    def get_top_rated_properties(cls, month, year):
        resp_payload = {'status_code': 200, 'data': None, 'error': None}

        month, year = int(month), int(year)

        data = {
            "properties": [
                {"id": 1, "date": "2024-12-01", "property_name": "Unit 24A - Masabni Bld", "property_image_url": "https://img.hostify.com/700000220/property/134e98b50e9ff22c0d7c66286f406c51-md.jpg", "rating": 1.0},
                {"id": 2, "date": "2024-12-15", "property_name": "Unit 3A - Masabni Bld", "property_image_url": "https://img.hostify.com/700000220/property/134e98b50e9ff22c0d7c66286f406c51-md.jpg", "rating": 2.0},
                {"id": 3, "date": "2024-12-30", "property_name": "Unit 1A - Masabni Bld", "property_image_url": "https://img.hostify.com/700000220/property/134e98b50e9ff22c0d7c66286f406c51-md.jpg", "rating": 4.0},
                {"id": 4, "date": "2025-01-01", "property_name": "Anna's Prop", "property_image_url": "https://img.hostify.com/700000220/property/134e98b50e9ff22c0d7c66286f406c51-md.jpg", "rating": 5.0},
                {"id": 5, "date": "2025-01-10", "property_name": "Mayu's Prop", "property_image_url": "https://img.hostify.com/700000220/property/134e98b50e9ff22c0d7c66286f406c51-md.jpg", "rating": 4.0},
                {"id": 6, "date": "2024-01-25", "property_name": "Amu's Prop", "property_image_url": "https://img.hostify.com/700000220/property/134e98b50e9ff22c0d7c66286f406c51-md.jpg", "rating": 3.0}
            ]
        }
        filtered_data = []
        try:
            # add business logic related to top rated properties....

            for property in data['properties']:
                pd = datetime.datetime.strptime(property['date'], "%Y-%m-%d")
                if month == pd.month and year == pd.year:
                    filtered_data.append(property)
            data['properties'] = filtered_data
        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload


class UnitPerformanceHelper:

    MONTHS_DICT = {
        1: 'january', 2: 'february', 3: 'march', 4: 'april', 5: 'may', 6: 'june', 7: 'july',
        8: 'august', 9: 'september', 10: 'october', 11: 'november', 12: 'december'
    }

    @classmethod
    def get_property_performance(cls, property_id, month, year):

        resp_payload = {'status_code': 400, 'data': None, 'error': None}

        data = {
            "total_revenue": {"amount": 0.0, "percent": 0.0},
            "average_daily_rate": {"amount": 0.0, "percent": 0.0},
            "occupancy_rate": {"amount": 0.0, "percent": 0.0},
            "investment_recovered": 0.0
        }

        try:
            start_date, end_date = f'{year}-{month}-1', f'{year}-{month}-{calendar.monthrange(year, month)[1]}'

            data.update({"start_date": start_date, "end_date": end_date, "last_sync": end_date})

            reservations_data = HostifyUtils.get_reservations_by_property_id_and_dates(
                hostify_property_id=property_id, start_date=start_date, end_date=end_date
            )

            resp_payload['status_code'] = reservations_data['status_code']

            if reservations_data['status_code'] == 200:
                hostify_data = reservations_data['data']
                for i in hostify_data.get('reservations', []):
                    data['total_revenue']['amount'] += i.get('revenue', 0)

                data['total_records'] = hostify_data.get('total', 0)
                total = 1 if not hostify_data.get('total') else hostify_data.get('total')

                # calculating average daily rate
                data['average_daily_rate']['amount'] = data['total_revenue']['amount'] / total

                # formatting float value
                data['average_daily_rate']['amount'] = float("%.2f" % data['average_daily_rate']['amount'])

        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_net_revenue(cls, property_id):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}
        data = {
            "net_revenue": {"amount": 0, "last_sync": "01-january-1900"},
            "total_revenue": 0,
            "operating_expenses": 0,
            "partment_fee": 0
        }
        try:
            pass
        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_property_nights_reserved(cls, property_id, year):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}

        data = {
            "total_bookings": 0,
            "out_of_bookings": 0,
            "january": 0,
            "february": 0,
            "march": 0,
            "april": 0,
            "may": 0,
            "june": 0,
            "july": 0,
            "august": 0,
            "september": 0,
            "october": 0,
            "november": 0,
            "december": 0,
        }

        try:
            start_date, end_date = f'{year}-1-1', f'{year}-12-31'

            reservations_data = HostifyUtils.get_reservations_by_property_id_and_dates(
                hostify_property_id=property_id, start_date=start_date, end_date=end_date
            )

            resp_payload['status_code'] = reservations_data['status_code']

            if reservations_data['status_code'] == 200:
                hostify_data = reservations_data['data']
                for i in hostify_data.get('reservations', []):
                    month = int(i['checkIn'].split('-')[1])
                    month = cls.MONTHS_DICT[month]
                    data[month] += i['nights']
                    data['total_bookings'] += i['nights']

            resp_payload['data'] = data

        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_bookings_availability(cls, user_id, property_id, month, year):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}

        data = {'price': 0, 'bookings': [], 'my_bookings': [], 'total_bookings': 0}

        try:
            landlord_bookings = LandlordBooking.objects.filter(user_id=user_id, hostify_property_id=property_id)

            start_date, end_date = f'{year}-{month}-1', f'{year}-{month}-{calendar.monthrange(year, month)[1]}'

            reservations_data = HostifyUtils.get_reservations_by_property_id_and_dates(
                hostify_property_id=property_id, start_date=start_date, end_date=end_date
            )

            resp_payload['status_code'] = reservations_data['status_code']

            if reservations_data['status_code'] == 200:
                hostify_data = reservations_data['data']
                for i in hostify_data.get('reservations', []):
                    if landlord_bookings.filter(start_date=i['checkIn'], end_date=i['checkOut']).exists():
                        data['my_bookings'].append({'from': i['checkIn'], 'to': i['checkOut']})
                    else:
                        data['bookings'].append({'from': i['checkIn'], 'to': i['checkOut']})

                data['total_bookings'] = hostify_data['total']

                if hostify_data.get('reservations', []):
                    data['price'] = hostify_data['reservations'][0]['price_per_night']

        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_property_reviews(cls, property_id):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}
        data = {
            "overall_reviews": 0.0, "reviews": []
        }
        try:
            reviews_data = HostifyUtils.get_reviews_by_property_id(property_id=property_id)

            resp_payload['status_code'] = reviews_data['status_code']

            if reviews_data['status_code'] == 200:
                reviews = reviews_data['data']
                reviews = [] if not reviews else reviews
                review_data = [{'guest_id': review['guest_id'], 'guest_name': '', 'created': review['created']} for review in reviews]
                code, msg, id_and_names = HostifyUtils.get_guest_ids_and_names(set(i['guest_id'] for i in review_data))

                if code == 200 and id_and_names:
                    for review in review_data:
                        review['guest_name'] = id_and_names.get(review['guest_id'])
                    data['reviews'] = review_data

        except Exception as e:
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_landlord_bookings(cls, user_id, detailed_resp):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}
        try:
            msg, data = HostifyUtils.get_reservations_by_user(user_id=user_id, detailed_resp=detailed_resp)

            resp_payload['data'] = data

            if msg == 'success':
                resp_payload['status_code'] = 200
            else:
                resp_payload['error'] = msg

        except Exception as e:
            resp_payload['error'] = str(e)

        return resp_payload

    @classmethod
    def create_landlord_booking(cls, data):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}

        try:
            status_code, msg, booking = HostifyUtils.create_landlord_reservation(**data)
            resp_payload['status_code'] = status_code

            if status_code == 200:
                resp_payload['data'] = LandlordBookingSerializer(booking).data
            else:
                resp_payload['error'] = msg
        except Exception as e:
            resp_payload['error'] = str(e)

        return resp_payload
