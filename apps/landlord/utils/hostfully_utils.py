import asyncio
import datetime
import platform
import time
import aiohttp
import requests
import pandas as pd
from django.conf import settings
from django.core.cache import cache

# class Cache:
#     """
#     Simple in-memory cache for store API responses.
#     """
#     cache_data = {}
#     cache_expiry = datetime.timedelta(minutes=60)  # Cache expiry time, set to 60 minutes.

#     @classmethod
#     def get(cls, key):
#         if key in cls.cache_data:
#             cached_time, data = cls.cache_data[key]
#             if datetime.datetime.now() - cached_time < cls.cache_expiry:
#                 return data

#     @classmethod
#     def set(cls, key, data):
#         """set cache data with key & time"""
#         cls.cache_data[key] = (datetime.datetime.now(), data)

class HostfullyUtils:
    APIKEY = settings.HOSTFULLY_CONFIG['api_key']
    AGENCY_UID = settings.HOSTFULLY_CONFIG['agency_uid']
    API_BASE_URL = settings.HOSTFULLY_CONFIG['api_base_url']

    HEADERS = {'Content-Type': 'application/json', 'X-HOSTFULLY-APIKEY': APIKEY}

    @classmethod
    def create_url(cls, endpoint):
        endpoint = endpoint[1:] if endpoint.startswith('/') else endpoint
        if cls.API_BASE_URL.endswith('/'):
            return f'{cls.API_BASE_URL}{endpoint}'
        else:
            return f'{cls.API_BASE_URL}/{endpoint}'

    @classmethod
    async def fetch_async(cls, url, session):
        async with session.get(url) as response:
            return await response.json(), response.status, response

    @classmethod
    def get_all_properties(cls, limit: int = 1000) -> pd.DataFrame:
        try:
            cache_key = f"properties:{cls.AGENCY_UID}:{limit}:"
            cached_data = cache.get(cache_key)
            st = datetime.datetime.now()
            if cached_data:
                print(f"Cache hit for properties with key: {cache_key}")
                # Use the cached data
                df_properties = pd.DataFrame(cached_data)
                et = datetime.datetime.now()
                print(f'get_properties()sss: {(et - st).total_seconds():.2f} sec(s)')
                return df_properties
            
            all_properties = []
            try:
                url = HostfullyUtils.create_url(f'properties?agencyUid={HostfullyUtils.AGENCY_UID}&_limit={limit}')
                temp = True
                status_codes = []
                while temp:
                    resp = requests.get(url, headers=HostfullyUtils.HEADERS)
                    if resp.status_code == 200:
                        status_codes.append(resp.status_code)
                        resp_data = resp.json()
                        temp = resp_data['properties']

                        if temp:
                            all_properties.extend(temp)

                        next_cursor = resp_data['_paging']['_nextCursor']
                        if next_cursor:
                            url = HostfullyUtils.create_url(
                                f'properties?agencyUid={HostfullyUtils.AGENCY_UID}&_limit={limit}&_cursor={next_cursor}')
                        else:
                            temp = False
                    else:
                        temp = False
                    if 200 in status_codes:
                        cache.set(cache_key, all_properties)  # Cache as a list of records

            except Exception as e:
                print('Exception at: get_all_properties(): ', e)
            et = datetime.datetime.now()
            print(f'get_all_properties(): {(et - st).total_seconds()} sec(s) time required ')
            
            # converting list to DataFrame
            return pd.DataFrame(all_properties)
        except Exception as e:
            print(f'got exeption at get_all_properties(): {e}')

    @classmethod
    def get_all_owners(cls) -> pd.DataFrame:
        cache_key = f"all_owners:{cls.AGENCY_UID}"
        cached_data = cache.get(cache_key)
        st = datetime.datetime.now()

        if cached_data:
            print(f"Cache hit for all_owners with key: {cache_key}")
            et = datetime.datetime.now()
            print(f'all_owners(): {(et - st).total_seconds():.2f} sec(s) time required ')
            return pd.DataFrame(cached_data)

        all_owners = []
        try:
            url = HostfullyUtils.create_url(f'owners?agencyUid={HostfullyUtils.AGENCY_UID}')
            temp = True
            while temp:
                resp = requests.get(url, headers=HostfullyUtils.HEADERS)
                if resp.status_code == 200:
                    resp_data = resp.json()
                    temp = resp_data['owners']

                    if temp:
                        all_owners.extend(temp)

                    # Pagination not implemented yet — keep temp = False unless paging is added
                    temp = False
                else:
                    temp = False

            cache.set(cache_key, all_owners)

        except Exception as e:
            print('Exception at: get_all_owners(): ', e)

        et = datetime.datetime.now()
        print(f'all_owners(): {(et - st).total_seconds():.2f} sec(s) time required ')
        return pd.DataFrame(all_owners)


    @classmethod
    def get_owners(cls) -> pd.DataFrame:
        cache_key = f"owners:{cls.AGENCY_UID}"
        cached_data = cache.get(cache_key)
        st = datetime.datetime.now()

        if cached_data:
            print(f"Cache hit for owners with key: {cache_key}")
            et = datetime.datetime.now()
            print(f'get_owners(): {(et - st).total_seconds():.2f} sec(s)')
            return pd.DataFrame(cached_data)

        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(HostfullyUtils._process_owners())

            all_owners = []
            for record in response_data:
                if record[1] == 200:
                    owners = record[0].get('owners', None)
                    if owners:
                        all_owners.extend(owners)

            # Cache the successful response
            cache.set(cache_key, all_owners)

            et = datetime.datetime.now()
            print(f'get_owners(): {(et - st).total_seconds():.2f} sec(s)')
            return pd.DataFrame(all_owners)

        except Exception as e:
            print('Exception at: get_owners(): ', e)

        return pd.DataFrame()



    @classmethod
    def get_properties_by_owner(cls, email) -> pd.DataFrame:
        st = datetime.datetime.now()
        cache_key = f"properties_by_owner:{cls.AGENCY_UID}:{email.lower().strip()}"
        cached_data = cache.get(cache_key)

        if cached_data:
            print(f"Cache hit for get_properties_by_owner with key: {cache_key}")
            et = datetime.datetime.now()
            print(f'get_properties_by_owner(): {(et - st).total_seconds():.2f} sec(s) time required')
            return pd.DataFrame(cached_data)

        all_properties = cls.get_all_properties()
        property_uid_list = list(all_properties['uid'])

        if str(platform.system()).lower() == 'windows':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

        response_data = asyncio.run(HostfullyUtils._process_property_ownership(property_uid_list=property_uid_list))
        df_prop_uid_n_comm_rate = []
        for record in response_data:
            if record[1] == 200:
                propertyOwnership = record[0].get('propertyOwnership', None)
                if propertyOwnership and propertyOwnership['owner']:
                    if str(propertyOwnership['owner']['email']).lower().strip() == str(email).lower().strip():
                        df_prop_uid_n_comm_rate.append({
                            'owner__propertyUid': propertyOwnership['propertyUid'],
                            'owner__uid': propertyOwnership['owner']['uid'],
                            'owner__email': propertyOwnership['owner']['email'],
                            'owner__firstName': propertyOwnership['owner']['firstName'],
                            'owner__lastName': propertyOwnership['owner']['lastName'],
                            'owner__phoneNumberAreaCode': propertyOwnership['owner']['phoneNumberAreaCode'],
                            'owner__phoneNumber': propertyOwnership['owner']['phoneNumber'],
                            'owner__businessName': propertyOwnership['owner']['businessName'],
                            'owner__agencyCommissionRate': propertyOwnership['owner']['agencyCommissionRate']
                        })

        df_prop_uid_n_comm_rate = pd.DataFrame(df_prop_uid_n_comm_rate)
        if not df_prop_uid_n_comm_rate.empty:
            filtered_properties = all_properties[all_properties['uid'].isin(
                df_prop_uid_n_comm_rate.owner__propertyUid.to_list()
            )]
            filtered_properties = filtered_properties.merge(
                df_prop_uid_n_comm_rate, left_on='uid', right_on='owner__propertyUid', how='left'
            )
        else:
            filtered_properties = pd.DataFrame()

        cache.set(cache_key, filtered_properties.to_dict(orient='records'))

        et = datetime.datetime.now()
        print(f'get_properties_by_owner(): {(et - st).total_seconds():.2f} sec(s) time required')
        return filtered_properties


    @classmethod
    def get_property_by_uid(cls, property_uid) -> pd.DataFrame:
        cache_key = f"property_by_uid:{property_uid}"
        cached_data = cache.get(cache_key)
        if cached_data:
            return pd.DataFrame(cached_data)

        df_property = pd.DataFrame()
        try:
            url = cls.create_url(f'properties/{property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)

            if resp.status_code == 200:
                df_property = pd.DataFrame([resp.json()['property']])
                if not df_property.empty:
                    df_property.rename(columns={'address': 'addrDict'}, inplace=True)
                    df_property = pd.concat([df_property, df_property['addrDict'].apply(pd.Series)], axis=1)
                    df_property.drop(columns='addrDict', inplace=True)
                    cache.set(cache_key, df_property.to_dict(orient='records'))
            else:
                raise Exception(f'{resp.status_code}: {resp.text}')
        except Exception as e:
            print('Exception at: get_property_by_uid(): ', e)

        return df_property


    @classmethod
    def get_orders(cls, property_uid_list, with_leads_data=False) -> pd.DataFrame:
        st = datetime.datetime.now()

        # Create a stable cache key using sorted UIDs and flag
        sorted_uids = sorted(property_uid_list)
        key_suffix = ",".join(sorted_uids)
        cache_key = f"orders:{cls.AGENCY_UID}:{key_suffix}:with_leads:{with_leads_data}"

        cached_data = cache.get(cache_key)
        if cached_data:
            print(f"Cache hit for get_orders with key: {cache_key}")
            et = datetime.datetime.now()
            print(f'get_orders(): {(et - st).total_seconds():.2f} sec(s) time required')
            return pd.DataFrame(cached_data)

        all_orders = []
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(cls._process_orders(property_uid_list=property_uid_list))
            for record in response_data:
                if record[1] == 200:
                    orders = record[0].get('orders', None)
                    if orders:
                        all_orders.extend(orders)

            if with_leads_data:
                df_orders = cls._merge_lead_with_order(all_orders)
            else:
                df_orders = pd.DataFrame(all_orders)

            # Cache result
            cache.set(cache_key, df_orders.to_dict(orient='records'))

            et = datetime.datetime.now()
            print(f'get_orders(): {(et - st).total_seconds():.2f} sec(s) time required')
            return df_orders

        except Exception as e:
            print('Exception at: get_orders(): ', e)
            return pd.DataFrame()


    @classmethod
    def get_orders_by_property(cls, property_uid: str) -> pd.DataFrame:
        cache_key = f"orders_by_property:{property_uid}"
        cached_data = cache.get(cache_key)
        if cached_data:
            return pd.DataFrame(cached_data)

        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(HostfullyUtils._process_orders(property_uid_list=[property_uid]))

            all_orders = []

            for record in response_data:
                if record[1] == 200:
                    orders = record[0].get('orders', None)
                    if orders:
                        all_orders.extend(orders)

            df = cls._merge_lead_with_order(all_orders)
            cache.set(cache_key, df.to_dict(orient='records'))
            return df
        except Exception as e:
            print('Exception at: get_orders_by_property(): ', e)
        return pd.DataFrame()


    @classmethod
    def get_reviews(cls, property_uid_list=None) -> pd.DataFrame:
        st = datetime.datetime.now()
        all_reviews = []

        if not property_uid_list:
            df_properties = cls.get_all_properties()
            property_uid_list = df_properties['uid'].to_list()

        # Generate cache key using sorted property UIDs
        sorted_uids = sorted(property_uid_list)
        key_suffix = ",".join(sorted_uids)
        cache_key = f"reviews:{cls.AGENCY_UID}:{key_suffix}"

        cached_data = cache.get(cache_key)
        if cached_data:
            print(f"Cache hit for get_reviews with key: {cache_key}")
            et = datetime.datetime.now()
            print(f'get_reviews(): {(et - st).total_seconds():.2f} sec(s) time required')
            return pd.DataFrame(cached_data)

        # Windows-specific async setup
        if str(platform.system()).lower() == 'windows':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

        try:
            response_data = asyncio.run(cls._process_reviews(property_uid_list=property_uid_list))
            for record in response_data:
                if record[1] == 200:
                    reviews = record[0].get('reviews', None)
                    if reviews:
                        all_reviews.extend(reviews)

            df_reviews = pd.DataFrame(all_reviews)
            if not df_reviews.empty:
                df_reviews['date'] = pd.to_datetime(df_reviews['date'])

            # Cache the reviews
            cache.set(cache_key, df_reviews.to_dict(orient='records'))

            et = datetime.datetime.now()
            print(f'get_reviews(): {(et - st).total_seconds():.2f} sec(s) time required')

            return df_reviews

        except Exception as e:
            print('Exception at: get_reviews(): ', e)

        return pd.DataFrame()


    @classmethod
    def get_property_status_for_today(cls, property_uid: str) -> str:
        try:
            today = datetime.datetime.now().date()

            df_property = HostfullyUtils.get_property_by_uid(property_uid=property_uid)

            df_orders = HostfullyUtils.get_orders_by_property(property_uid=property_uid)

            if df_orders.empty:
                return "Vacant"

            df_orders.rename(columns={'uid': 'orderUid'}, inplace=True)

            df_property_bookings = df_property.merge(df_orders, left_on='uid', right_on='lead_propertyUid', how='left')
            # df_property_bookings.fillna(0.0, inplace=True)

            # Check required columns
            if 'lead_checkInLocalDateTime' not in df_property_bookings.columns or \
                    'lead_checkOutLocalDateTime' not in df_property_bookings.columns or \
                    'lead_type' not in df_property_bookings.columns:
                return df_property_bookings.columns.tolist()

            # Convert date fields
            df_property_bookings['lead_checkInLocalDateTime'] = pd.to_datetime(
                df_property_bookings['lead_checkInLocalDateTime'], errors='coerce'
            )
            df_property_bookings['lead_checkOutLocalDateTime'] = pd.to_datetime(
                df_property_bookings['lead_checkOutLocalDateTime'], errors='coerce'
            )

            df_today_bookings = df_property_bookings[
                (df_property_bookings['lead_checkInLocalDateTime'].dt.date <= today) &
                (df_property_bookings['lead_checkOutLocalDateTime'].dt.date > today)
                ]

            if df_today_bookings.empty:
                return "Vacant"

            booking_types = df_today_bookings['lead_type'].str.upper()

            if booking_types.isin(['BLOCKED', 'BOOKING']).any():
                return "Occupied"

            if booking_types.isin(['INQUIRY', 'BOOKING_REQUEST']).any():
                return "Vacant"
            return "Vacant"

        except Exception as e:
            print(f"Error in get_property_status_for_today: {e}")
            return f"{e}"


    @classmethod
    def get_reviews_by_lead(cls, lead_uid_list):
        st = datetime.datetime.now()
        all_reviews = []

        # Generate a consistent cache key
        sorted_uids = sorted(lead_uid_list)
        key_suffix = ",".join(sorted_uids)
        cache_key = f"reviews_by_lead:{cls.AGENCY_UID}:{key_suffix}"

        cached_data = cache.get(cache_key)
        if cached_data:
            print(f"Cache hit for get_reviews_by_lead with key: {cache_key}")
            et = datetime.datetime.now()
            print(f'get_reviews_by_lead(): {(et - st).total_seconds():.2f} sec(s) time required')
            return pd.DataFrame(cached_data)

        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(cls._process_reviews_by_lead_uids(lead_uid_list=lead_uid_list))
            for record in response_data:
                if record[1] == 200:
                    reviews = record[0].get('reviews', None)
                    if reviews:
                        all_reviews.append(reviews[0])

            df_reviews = pd.DataFrame(all_reviews)

            # Cache the result
            cache.set(cache_key, df_reviews.to_dict(orient='records'))

            et = datetime.datetime.now()
            print(f'get_reviews_by_lead(): {(et - st).total_seconds():.2f} sec(s) time required')

            return df_reviews

        except Exception as e:
            print('Exception at: get_reviews_by_lead(): ', e)

        return pd.DataFrame()


    @classmethod
    def get_reviews_by_property(cls, property_uid: str):
        cache_key = f"reviews_by_property:{property_uid}"
        cached_data = cache.get(cache_key)
        if cached_data:
            return pd.DataFrame(cached_data)

        all_reviews = []
        property_uid_list = [property_uid]
        if str(platform.system()).lower() == 'windows':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

        response_data = asyncio.run(HostfullyUtils._process_reviews(property_uid_list=property_uid_list))
        for record in response_data:
            if record[1] == 200:
                reviews = record[0].get('reviews', None)
                if reviews:
                    all_reviews.extend(reviews)

        all_reviews = pd.DataFrame(all_reviews)
        if not all_reviews.empty:
            all_reviews['date'] = pd.to_datetime(all_reviews['date'])
            cache.set(cache_key, all_reviews.to_dict(orient='records'))

        return all_reviews


    @classmethod
    def get_transactions(cls, order_uid_list) -> pd.DataFrame:
        st = datetime.datetime.now()
        all_transactions = []

        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            # Create a consistent cache key using sorted UIDs
            sorted_uids = sorted(order_uid_list)
            key_suffix = ",".join(sorted_uids)
            cache_key = f"transactions:{cls.AGENCY_UID}:{key_suffix}"

            cached_data = cache.get(cache_key)
            if cached_data:
                print(f"Cache hit for get_transactions with key: {cache_key}")
                et = datetime.datetime.now()
                print(f'get_transactions(): {(et - st).total_seconds():.2f} sec(s) time required')
                return pd.DataFrame(cached_data)

            # If not cached, fetch from API
            response_data = asyncio.run(cls._process_transactions(order_uid_list=order_uid_list))

            for record in response_data:
                if record[1] == 200:
                    transactions = record[0].get('transactions', None)
                    if transactions:
                        all_transactions.extend(transactions)

            df_transactions = pd.DataFrame(all_transactions)

            # Cache the result
            cache.set(cache_key, df_transactions.to_dict(orient='records'))

            et = datetime.datetime.now()
            print(f'get_transactions(): {(et - st).total_seconds():.2f} sec(s) time required')

            return df_transactions

        except Exception as e:
            print('Exception at: get_transactions(): ', e)

        return pd.DataFrame()


    @classmethod
    def create_landlord_reservation(cls, **kwargs):
        status_code, msg, obj = 200, None, None
        try:
            url = cls.create_url('leads')
            data = {
                "propertyUid": kwargs['property_uid'],
                "source": kwargs['source'],
                "status": kwargs['status'],
                "leadType": kwargs['lead_type'],
                "checkInLocalDate": kwargs['check_in_local_date'],
                "checkOutLocalDate": kwargs['check_out_local_date'],
                "agencyUid": cls.AGENCY_UID,

                "securityDeposit": 0,
                "totalPrice": 0,

                "quoteOverrides": {
                    "rent": {
                        "rentBaseNetPrice": 0,
                        "rentNetPrice": 0,
                        "extraGuestsNetPrice": 0,
                        "taxationRate": 0,
                        "taxAmount": 0,
                        "extraGuestsBaseNetPrice": 0
                    },
                    "fees": {
                        "cleaningFee": {
                            "netPrice": 0,
                            "taxationRate": 0
                        }
                    }
                },
                
                "guestInformation": {
                    "state": "CA",
                    "countryCode": "US",
                    "adultCount": kwargs['guests'],
                    "childrenCount": 0,
                    "petCount": 0,
                    "infantCount": 0,
                    "firstName": kwargs.get('first_name'),
                    "lastName": kwargs.get('last_name'),
                    "email": kwargs['email'],
                    "phoneNumber": '',
                    "cellPhoneNumber": kwargs['phone'],
                    "preferredLocale": "en_US",
                    "arrivalLocalDateTime": f"{kwargs['check_in_local_date']}T00:00:00",
                    "departureLocalDateTime": f"{kwargs['check_out_local_date']}T00:00:00",
                },
            }

            resp = requests.post(url, json=data, headers=HostfullyUtils.HEADERS)
            status_code = resp.status_code

            if status_code == 201:
                status_code, msg = 200, 'success'
            else:
                msg = resp.json().get('apiErrorMessage', 'Something went wrong')

            obj = resp.json()
        except Exception as e:
            status_code = 400
            msg = str(e)

        return status_code, msg, obj

    @classmethod

    def get_properties_with_avg_reviews(cls, email=None):
        if email:
            properties = cls.get_properties_by_owner(email)
        else:
            properties = cls.get_all_properties()

        if properties.empty:
            return properties

        property_uid_list = list(properties['uid'])

        avg_property_reviews = cls.get_reviews(property_uid_list)
        if not avg_property_reviews.empty:
            avg_property_reviews = avg_property_reviews[['propertyUid', 'rating']].groupby(by='propertyUid').mean()
        else:
            avg_property_reviews = pd.DataFrame([{'propertyUid': i, 'rating': 0.0} for i in property_uid_list])

        properties = properties.merge(avg_property_reviews, left_on='uid', right_on='propertyUid', how='left')
        properties['unit'] = 1
        properties.fillna(0, inplace=True)
        properties.rename(columns={'address': 'addrDict'}, inplace=True)
        properties = pd.concat([properties, properties['addrDict'].apply(pd.Series)], axis=1)
        properties.drop(columns='addrDict', inplace=True)
        properties.rename(columns={
            'uid': 'id', 'rating': 'average_rating', 'pictureLink': 'thumbnail_file', 'zipCode': 'zipcode',
            'longitude': 'lng', 'latitude': 'lat',
        }, inplace=True)

        properties['status'] = properties['id'].apply(lambda uid: cls.get_property_status_for_today(uid))

        return properties

    @classmethod
    def get_property_orders_transactions_ratings_data(cls, property_uid):
        df_property = pd.DataFrame()
        try:
            st = datetime.datetime.now()

            cache_key = f"property_orders_transactions_ratings:{cls.AGENCY_UID}:{property_uid}"
            cached_data = cache.get(cache_key)
            if cached_data:
                print(f"Cache hit for get_property_orders_transactions_ratings_data with key: {cache_key}")
                return pd.DataFrame(cached_data), ''

            # --- Fetch property data ---
            property_url = cls.create_url(f'properties/{property_uid}')
            resp_property = requests.get(url=property_url, headers=cls.HEADERS)

            if resp_property.status_code != 200:
                return df_property, ', '.join(resp_property.json().values())

            df_property = pd.DataFrame([resp_property.json()['property']])
            if df_property.empty:
                return df_property, ''

            # --- Fetch orders ---
            order_url = cls.create_url(f'orders?propertyUid={property_uid}')
            resp_orders = requests.get(url=order_url, headers=cls.HEADERS)

            df_orders = get_empty_orders_dataframe()
            if resp_orders.status_code == 200:
                df_orders = pd.DataFrame(resp_orders.json()['orders'])

            if df_orders.empty:
                df_orders = get_empty_orders_dataframe()

            df_orders['propertyUid'] = property_uid
            df_orders.rename(columns={'uid': 'orderUid'}, inplace=True)

            # --- Fetch transactions ---
            df_transactions = cls.get_transactions(order_uid_list=list(set(df_orders['orderUid'].to_list())))

            if df_transactions.empty:
                df_transactions = get_empty_transaction_dataframe()

            df_transactions.rename(columns={'uid': 'transactionUid', 'orderUid': 'trans_OrderUid'}, inplace=True)
            df_orders = df_orders.merge(df_transactions, left_on='orderUid', right_on='trans_OrderUid', how='left')

            df_orders.rename(columns={'uid': 'orderUid'}, inplace=True)
            df_property = df_property.merge(df_orders, left_on='uid', right_on='propertyUid', how='left')

            # --- Expand address ---
            df_property.rename(columns={'address': 'addrDict'}, inplace=True)
            df_property = pd.concat([df_property, df_property['addrDict'].apply(pd.Series)], axis=1)
            df_property.drop(columns=['addrDict'], inplace=True)

            # --- Reviews ---
            avg_property_reviews = cls.get_reviews([property_uid])
            if not avg_property_reviews.empty:
                avg_property_reviews.rename(columns={'uid': 'reviewUid'}, inplace=True)
                avg_property_reviews = (
                    avg_property_reviews[['propertyUid', 'rating']]
                    .groupby(by='propertyUid')
                    .mean()
                    .reset_index()
                )
                df_property = df_property.merge(avg_property_reviews, left_on='uid', right_on='propertyUid', how='left')
            else:
                df_property['propertyUid'] = property_uid
                df_property['rating'] = 0

            df_property['unit'] = 1
            df_property.fillna(0, inplace=True)

            # Cache final result
            cache.set(cache_key, df_property.to_dict(orient='records'))

            et = datetime.datetime.now()
            print(f'get_property_orders_transactions_ratings_data(): {(et - st).total_seconds():.2f} sec(s) time required')
            return df_property, ''

        except Exception as e:
            print('Exception: ', e)
            return df_property, str(e)


    # helper methods....
    @classmethod
    def _merge_lead_with_order(cls, all_orders) -> pd.DataFrame:
        if not all_orders:
            return pd.DataFrame(all_orders)

        lead_uid_list = []

        for order in all_orders:
            lead_uid_list.append(order['leadUid'])

            order.update({
                f'lead_{i}': None for i in (
                    'propertyUid', 'agencyUid', 'checkInZonedDateTime', 'checkOutZonedDateTime',
                    'checkInLocalDateTime', 'checkOutLocalDateTime', 'status', 'type', 'source',
                    'bookedUtcDateTime', 'externalBookingId', 'guestInformation'
                )
            })

        if str(platform.system()).lower() == 'windows':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

        lead_response_data = asyncio.run(HostfullyUtils._process_leads(lead_uid_list=lead_uid_list))

        for lead_response in lead_response_data:

            if lead_response[1] == 200:
                lead = lead_response[0]['lead']

                for order in all_orders:
                    if lead['uid'] == order['leadUid']:
                        order.update({
                            f'lead_{i}': lead.get(i) for i in (
                                'propertyUid', 'agencyUid', 'checkInZonedDateTime', 'checkOutZonedDateTime',
                                'checkInLocalDateTime', 'checkOutLocalDateTime', 'status', 'type', 'source',
                                'bookedUtcDateTime', 'externalBookingId', 'guestInformation'
                            )
                        })
                        break

        all_orders = pd.DataFrame(all_orders)
        all_orders['lead_checkInLocalDateTime'] = pd.to_datetime(all_orders['lead_checkInLocalDateTime'])
        all_orders['lead_checkOutLocalDateTime'] = pd.to_datetime(all_orders['lead_checkOutLocalDateTime'])
        all_orders['lead_checkInZonedDateTime'] = pd.to_datetime(all_orders['lead_checkInZonedDateTime'])
        all_orders['lead_checkOutZonedDateTime'] = pd.to_datetime(all_orders['lead_checkOutZonedDateTime'])
        return all_orders

    # async helper methods....

    @classmethod
    async def _process_reviews(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = HostfullyUtils.create_url(f'/reviews?agencyUid={cls.AGENCY_UID}&propertyUid={uid}&_limit=1000')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_reviews_by_lead_uids(cls, lead_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in lead_uid_list:
                url = HostfullyUtils.create_url(f'/reviews?leadUid={uid}')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_orders(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = HostfullyUtils.create_url(f'/orders?agencyUid={cls.AGENCY_UID}&propertyUid={uid}')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_leads(cls, lead_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in lead_uid_list:
                url = HostfullyUtils.create_url(f'/leads/{uid}?agencyUid={cls.AGENCY_UID}&_limit=10000')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_property_ownership(cls, property_uid_list):
        results = []
        uids_to_fetch = []
        session_tasks = []

        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            for uid in property_uid_list:
                cache_key = f"property_ownership:{cls.AGENCY_UID}:{uid}"
                cached = cache.get(cache_key)

                if cached:
                    print(f"Cache hit for property_ownership UID: {uid}")
                    results.append((cached, 200, None))  # Mimic structure: (json_data, status_code, response)
                else:
                    url = HostfullyUtils.create_url(f'/property-ownership/{uid}?agencyUid={cls.AGENCY_UID}')
                    task = asyncio.create_task(cls.fetch_async(url, session))
                    session_tasks.append((uid, task))

            if session_tasks:
                fetched = await asyncio.gather(*(t[1] for t in session_tasks))
                for (uid, _), (json_data, status, response) in zip(session_tasks, fetched):
                    if status == 200:
                        cache.set(f"property_ownership:{cls.AGENCY_UID}:{uid}", json_data)
                    results.append((json_data, status, response))

        return results


    @classmethod
    async def _process_transactions(cls, order_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in order_uid_list:
                url = HostfullyUtils.create_url(f'/transactions?orderUid={uid}')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)


    @classmethod
    async def _process_owners(cls):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            url = HostfullyUtils.create_url(f'owners?agencyUid={HostfullyUtils.AGENCY_UID}')
            task = asyncio.create_task(cls.fetch_async(url, session))
            tasks.append(task)
            return await asyncio.gather(*tasks)
    
    @classmethod
    def get_all_booking_leads(cls):
        response, msg = [], "failed"
        try:
            url = cls.create_url(f'leads?agencyUid={cls.AGENCY_UID}')
            resp = requests.get(url, headers=cls.HEADERS)
            if resp.status_code == 200:
                response, msg = resp.json()['leads'], 'success'
        except Exception as e:
            msg = str(e)
        return response, msg


def get_empty_transaction_dataframe():
    return pd.DataFrame([
        {'uid': None, 'transactionId': None, 'createdZonedDateTime': None, 'type': None,
         'amount': None, 'manual': None, 'referenceTransactionId': None, 'notes': None,
         'errorMessage': None, 'status': None, 'transactionFees': None, 'orderUid': None}
    ])


def get_empty_orders_dataframe():
    return pd.DataFrame([
        {'uid': None, 'leadUid': None, 'creationUtcDateTime': None, 'updatedUtcDateTime': None,
         'rent': None, 'securityDeposit': None, 'fees': None, 'services': None, 'adjustments': None,
         'rateMultiplier': None, 'currency': None, 'totalAmount': None, 'totalTaxesAmount': None,
         'channelCommission': None, 'adjustmentItems': None, 'externalOrderId': None}
    ])


def get_empty_reviews_dataframe():
    return pd.DataFrame([
        {'uid': 'string', 'author': 'string', 'title': 'string', 'content': 'string', 'rating': 0,
         'date': '1990-03-25', 'propertyUid': 'string', 'leadUid': 'string', 'source': 'string', 'privateFeedback': 'string',
         'reviewResponse': {'content': 'string', 'author': 'string', 'responseDateTimeUTC': '1990-11-27T13:30:07'},
         'ratingCategories': [{'category': 'ACCURACY', 'rate': 0, 'comment': 'string'}],
         'updatedUtcDateTime': '1990-11-27T13:30:07'}
    ])
