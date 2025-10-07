import asyncio
import datetime
import platform
import time
from collections import defaultdict
import aiohttp
import numpy as np
import pandas as pd
import requests

from django.conf import settings
from apps.booking_engine.models import (PropertyModel,PropertyPhotoGallery,PropertyAddress,PropertyAmenities,PropertyPricing,BedTypes)
from django.core.cache import cache


class Utils:

    HEADERS = {
        'Content-Type': 'application/json',
        'X-HOSTFULLY-APIKEY': settings.HOSTFULLY_CONFIG['api_key']
    }

    AGENCY_UID = settings.HOSTFULLY_CONFIG['agency_uid']

    @classmethod
    def create_url(cls, endpoint):
        base_url = settings.HOSTFULLY_CONFIG['api_base_url']
        endpoint = endpoint[1:] if endpoint.startswith('/') else endpoint
        return f'{base_url}{endpoint}'

    @classmethod
    async def fetch_async(cls, url, session):
        async with session.get(url) as response:
            return await response.json(), response.status, response

    @classmethod
    def normalize_property_data(cls, properties):
        normalize_properties = []
        try:
            for p in properties:
                dict_vals_keys = [k for k, v in p.items() if type(v) is dict]
                dict_items = {k: p.pop(k, None) for k in dict_vals_keys}

                l = {}
                for k, v in dict_items.items():
                    if type(v) is dict:
                        for k1, v1 in v.items():
                            l[f'{k}__{k1}'] = v1
                # end of inner-loop
                p.update(l)
                normalize_properties.append(p)
            # end of outer-loop
        except Exception as e:
            print(f'Exception: {e}')
        return normalize_properties

    @classmethod
    def _merge_other_photos_with_property_df(cls, df_properties):
        # get photos data
        df_photos = cls.get_photos(df_properties['uid'].to_list())
        df_properties = df_properties.merge(df_photos, left_on='uid', right_on='photos_propertyUid', how='left')
        df_properties.drop(columns='photos_propertyUid', inplace=True)

        # replacing photos NaN values to empty list
        df_properties['photos'] = df_properties['photos'].apply(
            lambda x: [] if isinstance(x, float) and np.isnan(x) else x)
        return df_properties

    @classmethod
    def get_properties(cls, for_date=None, limit=100000):
        st = time.time()
        df_properties = pd.DataFrame()

        try:
            # Creating cache key based on input parameters like `for_date` and `limit`
            cache_key = f"properties:{cls.AGENCY_UID}:{limit}:{for_date if for_date else 'none'}"
            cached_data = cache.get(cache_key)

            if cached_data:
                print(f"Cache hit for properties with key: {cache_key}")
                # Use the cached data
                df_properties = pd.DataFrame(cached_data)
                print(f'get_properties()sss: {"%.2f" % (time.time() - st)}sec(s)')
                return df_properties

            flag = True
            all_properties_list = []
            url = cls.create_url(f'properties?agencyUid={cls.AGENCY_UID}&_limit={limit}')
            status_codes = []
            while flag:
                response = requests.get(url, headers=cls.HEADERS)
                status_codes.append(response.status_code)
                if response.status_code == 200:
                    response_data = response.json()
                    properties, next_cursor = response_data['properties'], response_data['_paging']['_nextCursor']
                    if properties:
                        all_properties_list.extend(cls.normalize_property_data(properties))
                        if next_cursor:
                            url = cls.create_url(
                                f'properties?agencyUid={cls.AGENCY_UID}&_cursor={next_cursor}&_limit={limit}')
                        else:
                            flag = False
                    else:
                        flag = False
                else:
                    error = f'{response.status_code}:' + ', '.join(response.json().values())
                    print(f'Error: {error}')
                    flag = False
            # end of while

            # convert all_properties_list to dataframe
            df_properties = pd.DataFrame(all_properties_list)
            # print(all_properties_list,"all_properties_list")
            # fetching all reviews of all properties and merging with df_properties
            df_reviews = cls.get_multi_properties_reviews(df_properties.uid)
            # df_rooms = cls.get_properties_rooms(df_properties.uid)
            # df_properties['rooms'] = df_rooms
            # merging other-photos
            df_properties = cls._merge_other_photos_with_property_df(df_properties=df_properties)
            df_properties = df_properties.merge(df_reviews, left_on='uid', right_on='review_propertyUid', how='left')

            # filter only is-active True properties
            # df_properties = df_properties[df_properties['isActive']]
            
            # update property-public name
            df_properties['name'] = df_properties['uid'].apply(lambda uid: cls.get_property_public_name(property_uid=uid))
            # update property-room bed types and there count
            # df_properties['rooms'] = df_properties['uid'].apply(lambda uid: cls.get_properties_rooms(property_uid=uid))

            # update property-public name
            df_properties['name'] = df_properties['uid'].apply(lambda uid: cls.get_property_public_name(property_uid=uid))
            # set dynamic value for date if available else set base-price
            if for_date:
                df_dynamic_pricing = Utils.get_pricing_for_date(df_properties.uid, for_date=for_date)
                df_properties = df_properties.merge(df_dynamic_pricing, left_on='uid', right_on='propertyUid', how='left')
                df_properties['total_price'] = df_properties['total_price'].fillna(df_properties['pricing__dailyRate'])

            # reset df-properties index after merging df-photos into it
            df_properties.reset_index(drop=True, inplace=True)
            # Cache the data
            if 200 in status_codes:
                cache.set(cache_key, df_properties.to_dict(orient='records'))  # Cache as a list of records

        except requests.exceptions.ConnectionError as e:
            print('Connection Error: ', e)

        except Exception as e:
            print('Exception at: get_properties(): ', e)

        et = time.time()
        print(f'get_properties(): {"%.2f" % (et-st)}sec(s)')
        return df_properties

    @classmethod
    def get_filtered_properties(cls, location=None, checkin=None, checkout=None, guests=1):
        checkin = datetime.datetime.today().strftime('%Y-%m-%d') if not checkin else checkin
        checkout = datetime.datetime.today().strftime('%Y-%m-%d') if not checkout else checkout
        checkin_date = datetime.datetime.strptime(checkin, '%Y-%m-%d')
        checkout_date = datetime.datetime.strptime(checkout, '%Y-%m-%d')

        length_of_stay = (checkout_date - checkin_date).days
        # print(length_of_stay)
        try:
            df_properties = pd.DataFrame(cls.get_properties_list())
            

            if location:
                df_properties = df_properties[df_properties['city'].str.lower() == str(location).lower()]

            if guests:
                df_properties = df_properties[df_properties['max_guests'] >= int(guests)]

            if length_of_stay > 0 :
                df_properties = df_properties[int(length_of_stay) >= df_properties['min_stay']]

            if checkin or (checkin and checkout):
                uids = cls.get_avail_prop_uids_from_to_date(df_properties['property_uid'].to_list(), checkin=checkin, checkout=checkout)
                df_properties = df_properties[~df_properties['property_uid'].isin(uids)]

            # merging average pricing with properties & replacing avg-price with daily-rate if property having 0 avg-price
            # print("df_properties.uid",df_properties.property_uid)
            # print(df_properties.to_dict(orient='records'))
            df_avg_pricing = cls.get_quote(property_uid_list=df_properties.property_uid, from_date=checkin, to_date=checkout, guests=guests)
            df_properties['property_uid'] = df_properties['property_uid'].astype(str)
            df_avg_pricing['propertyUid'] = df_avg_pricing['propertyUid'].astype(str)
            df_properties = df_properties.merge(df_avg_pricing, left_on='property_uid', right_on='propertyUid', how='left')
            # df_properties['total_price'] = df_properties['base_total'].mask(df_properties['base_total'] == 0, df_properties['daily_rate'])
            df_properties['total_price'] = df_properties.apply(
                    lambda row: row['base_total'] / row['length_of_stay'] if row['length_of_stay'] else 0,
                    axis=1
                )
            df_properties.reset_index(drop=True, inplace=True)

            return df_properties
        except Exception as e:
            print('Exception at: Utils.get_filtered_properties(): ', e)
        return pd.DataFrame()

    @classmethod
    def get_property(cls, property_uid):
        cache_key = f"property:{property_uid}"
        cached_data = cache.get(cache_key)

        if cached_data:
            print(f"Cache hit for property {property_uid}")
            return cached_data

        property_data = None
        try:
            url = cls.create_url(f'properties/{property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)

            if resp.status_code == 200:
                property_data = resp.json()['property']

                # reviews-section-started
                resp = requests.get(cls.create_url(f'reviews?propertyUid={property_uid}&_limit=100000'), headers=cls.HEADERS)
                if resp.status_code == 200:
                    try:
                        reviews = resp.json()['reviews']
                        ratings = [review['rating'] for review in reviews]
                        overall_reviews = sum(ratings) / len(ratings) if len(ratings) else 0.0
                        property_data.update({
                            'overall_reviews': float('%.2f' % overall_reviews), 'reviews_count': len(ratings)
                        })
                    except Exception as e:
                        property_data.update({'overall_reviews': 0.0, 'reviews_count': 0})
                else:
                    property_data.update({'overall_reviews': 0.0, 'reviews_count': 0})

                # set response-data into cache
                cache.set(cache_key, property_data)
        except Exception as e:
            print('Exception at: get_property(): ', e)
        return property_data

    @classmethod
    def get_booking_history(cls, email, today, guest_emails):
        df_bookings_history = pd.DataFrame()
        try:
            df_properties = cls.get_properties()
            if df_properties.empty:
                return pd.DataFrame()

            df_amenities = cls.get_properties_amenities(property_uid_list=df_properties.uid.to_list())
            df_orders = cls.get_orders(property_uid_list=df_properties.uid.to_list())
            df_leads = cls.get_leads(property_uid_list=df_properties.uid.to_list())
            df_properties = df_properties.merge(df_amenities, left_on='uid', right_on='amenity_propertyUid', how='left')
            df_leads = df_leads.merge(df_properties, left_on='propertyUid', right_on='uid', how='left')
            df_orders = df_orders.merge(df_leads, left_on='leadUid', right_on='leadUid', how='outer')
            df_orders = pd.concat([df_orders, df_orders['guestInformation'].apply(pd.Series)], axis=1)
            df_orders = df_orders.assign(nights_count=df_orders.apply(cls.lambda_nights_count, axis=1))  # lambda x: len(x['rent']['rentBreakdowns']), axis=1))

            df_orders['email'] = df_orders['email'].str.lower()

            guest_emails.append(email)
            df_orders = df_orders[df_orders['email'].isin(guest_emails)]

            df_past = df_orders.loc[(df_orders['checkInLocalDateTime'] < today) & (df_orders['checkOutLocalDateTime'] < today), :].copy()

            df_future = df_orders.loc[(df_orders['checkInLocalDateTime'] > today) & (df_orders['checkOutLocalDateTime'] > today), :].copy()

            df_present = df_orders.loc[(df_orders['checkInLocalDateTime'] < today) & (df_orders['checkOutLocalDateTime'] > today), :].copy()

            df_past['custom_status'] = 'PAST'
            df_future['custom_status'] = 'FUTURE'
            df_present['custom_status'] = 'PRESENT'

            df_bookings_history = pd.concat([df_past, df_present, df_future])
            df_bookings_history.fillna('', inplace=True)
        except Exception as e:
            print('Exception at: get_booking_history(): ', e)
        return df_bookings_history

    @classmethod
    def lambda_nights_count(cls, row):
        try:
            return len(row['rent']['rentBreakdowns'])
        except:
            return 0

    @classmethod
    def get_avail_prop_uids_from_to_date(cls, property_uid_list, checkin, checkout=None):
        try:
            df_orders = cls.get_orders(property_uid_list)

            if df_orders.empty:
                return []

            df_leads = cls.get_leads(property_uid_list=property_uid_list)

            if df_leads.empty:
                return []

            df_leads = df_leads[(df_leads['status'].isin(['BOOKED', 'CLOSED'])) & (df_leads['type'] == 'BOOKING')]

            df_leads = df_leads[['leadUid', 'propertyUid', 'checkInLocalDateTime', 'checkOutLocalDateTime']]
            df_leads['checkInLocalDateTime'] = pd.to_datetime(df_leads['checkInLocalDateTime'])
            df_leads['checkOutLocalDateTime'] = pd.to_datetime(df_leads['checkOutLocalDateTime'])

            df_orders = df_orders[['orderUid', 'leadUid']]
            df_orders = df_orders.merge(df_leads, left_on='leadUid', right_on='leadUid', how='inner')
            df_orders.reset_index(drop=True, inplace=True)

            if checkin and checkout:
                df_orders = df_orders[
                    (df_orders['checkInLocalDateTime'] < f'{checkout} 11:00:00') &
                    (df_orders['checkOutLocalDateTime'] > f'{checkin} 15:00:00')
                ]

            if not df_orders.empty:
                return set(df_orders['propertyUid'].to_list())
            else:
                return []

        except Exception as e:
            print(f'Exception at: merge_order_lead_data(): ', e)
        return None

    @classmethod
    def get_property_details(cls, property_uid, for_date=None):
        df_property = pd.DataFrame()
        try:
            cache_key = f"property_details__{property_uid}__for_date__{for_date if for_date else 'none'}"
            cached_data = cache.get(cache_key)

            if cached_data:
                print(f"Cache hit for property details with key: {cache_key}")
                return pd.DataFrame(cached_data)

            url = cls.create_url(f'properties/{property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)

            if resp.status_code == 200:
                prop = resp.json()['property']
                prop = cls.normalize_property_data([prop])[0]
                df_property = pd.DataFrame([prop])

            if not df_property.empty:
                # merging other-photos
                df_property = cls._merge_other_photos_with_property_df(df_properties=df_property)

                # merging property-description
                df_prop_desc = pd.DataFrame(cls.get_property_description(property_uid=property_uid))
                df_property = df_property.merge(df_prop_desc, left_on='uid', right_on='prop_desc__propertyUid', how='left')

                # merging property-rules
                df_prop_rules = cls.get_property_rules(property_uid=property_uid)
                df_property = df_property.merge(df_prop_rules, left_on='uid', right_on='prop_rules__propertyUid', how='left')

                # merging property-amenities
                df_prop_amenities = cls.get_property_amenities(property_uid=property_uid)
                df_property = df_property.merge(df_prop_amenities, left_on='uid', right_on='prop_amenities__propertyUid', how='left')

                # merging property-reviews
                df_prop_reviews = cls.get_property_reviews(property_uid=property_uid)
                df_property = df_property.merge(df_prop_reviews, left_on='uid', right_on='prop_reviews__propertyUid', how='left')

                # fetching all reviews of all properties and merging with df_properties
                df_reviews = cls.get_multi_properties_reviews(property_uid_list=[property_uid])
                df_property = df_property.merge(df_reviews, left_on='uid', right_on='review_propertyUid', how='left')

                # set dynamic value for date if available else set base-price
                if for_date:
                    df_dynamic_pricing = Utils.get_pricing_for_date([property_uid], for_date=for_date)
                    df_property = df_property.merge(df_dynamic_pricing, left_on='uid', right_on='propertyUid', how='left')
                    df_property['total_price'] = df_property['total_price'].fillna(df_property['pricing__dailyRate'])

                df_property.drop(columns=['prop_desc__propertyUid', 'prop_rules__propertyUid', 'prop_amenities__propertyUid'], inplace=True)

                df_property.reset_index(inplace=True, drop=True)

                # set data to cache
                cache.set(key=cache_key, data=df_property.to_dict(orient='records'))

        except Exception as e:
            print('Exception at: get_property_details(): ', e)

        return df_property

    @classmethod
    def get_property_rules(cls, property_uid):
        d = {'prop_rules__propertyUid': property_uid, 'property_rules': []}
        try:
            url = cls.create_url(f'property-rules?propertyUid={property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)
            if resp.status_code == 200:
                d['property_rules'] = resp.json()['propertyRules']
        except Exception as e:
            print('Exception at: get_property_rules(): ', e)

        df_property_rules = pd.DataFrame([d])
        return df_property_rules

    @classmethod
    def get_property_amenities(cls, property_uid):
        d = {'prop_amenities__propertyUid': property_uid, 'property_amenities': []}
        try:
            url = cls.create_url(f'amenities?propertyUid={property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)
            if resp.status_code == 200:
                d['property_amenities'] = resp.json()['amenities']
        except Exception as e:
            print('Exception at: get_property_amenities(): ', e)

        df_property_amenities = pd.DataFrame([d])
        return df_property_amenities

    @classmethod
    def get_properties_amenities(cls, property_uid_list):
        all_amenities = {i: {'propertyUid': i, 'amenities': []} for i in set(property_uid_list)}
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(cls._process_property_amenities(property_uid_list))

            for record in response_data:
                if record[1] == 200:
                    amenities = record[0].get('amenities', [])
                    for amenity in amenities:
                        all_amenities[amenity['propertyUid']]['amenities'].append(amenity)

        except Exception as e:
            print('Exception at: get_properties_amenities(): ', e)

        df_amenities = pd.DataFrame(list(all_amenities.values()))
        df_amenities.rename(columns={'propertyUid': 'amenity_propertyUid'}, inplace=True)
        return df_amenities

    @classmethod
    def get_multi_properties_reviews(cls, property_uid_list):
        resp_reviews = {}
        all_reviews = {
            property_uid: {'review_propertyUid': property_uid, 'grouped_reviews': {}, 'reviews_count': 0}
            for property_uid in set(property_uid_list)
        }
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            response_data = asyncio.run(cls._process_reviews(property_uid_list))

            for record in response_data:
                if record[1] == 200:
                    reviews = record[0].get('reviews', [])
                    for review in reviews:
                        source = review['source'].lower()
                        rating = review['rating']

                        if source not in all_reviews[review['propertyUid']]['grouped_reviews']:
                            all_reviews[review['propertyUid']]['grouped_reviews'][source] = []

                        all_reviews[review['propertyUid']]['reviews_count'] += 1
                        all_reviews[review['propertyUid']]['grouped_reviews'][source].append(rating)

            for k, v in all_reviews.items():
                resp_reviews[k] = {'review_propertyUid': k, 'grouped_reviews': {}, 'overall_reviews': 0.0, 'reviews_count': v['reviews_count']}

                for source, rating in v['grouped_reviews'].items():
                    avg_review = sum(rating) / len(rating) if rating else 0.0
                    resp_reviews[k]['grouped_reviews'][source] = float('%.2f' % avg_review)
                    resp_reviews[k]['overall_reviews'] += avg_review

                if len(resp_reviews[k]['grouped_reviews']):
                    resp_reviews[k]['overall_reviews'] = resp_reviews[k]['overall_reviews'] / len(resp_reviews[k]['grouped_reviews'])

                resp_reviews[k]['overall_reviews'] = float('%.2f' % resp_reviews[k]['overall_reviews'])

        except Exception as e:
            print('Exception at: get_multi_properties_reviews(): ', e)

        df_reviews = pd.DataFrame(list(resp_reviews.values()))
        return df_reviews

    @classmethod
    def get_property_reviews(cls, property_uid):
        d = {'prop_reviews__propertyUid': property_uid, 'property_reviews': []}

        try:
            url = cls.create_url(f'reviews?propertyUid={property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)
            if resp.status_code == 200:
                reviews = resp.json()['reviews']

                for i in reviews:
                    _ = [i.pop(j, None) for j in ['reviewResponse', 'ratingCategories']]

                d['property_reviews'] = reviews

        except Exception as e:
            print('Exception at: get_property_reviews(): ', e)

        df_property_reviews = pd.DataFrame([d])
        return df_property_reviews
    @classmethod
    def get_properties_rooms(cls, property_uid):
        d = {'prop_reviews__propertyUid': property_uid, 'property_reviews': []}

        try:
            url = cls.create_url(f'rooms?propertyUid={property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)
            if resp.status_code == 200:
                rooms = resp.json()['rooms']

                for i in rooms:
                    _ = [i.pop(j, None) for j in ['hasPrivateBathroom', 'roomType']]
                
                d['property_rooms'] = rooms
                
        except Exception as e:
            print('Exception at: get_property_reviews(): ', e)
        return d['property_rooms']

    @classmethod
    def get_photos(cls, property_uid_list):
        df_photos = pd.DataFrame()
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            all_photos = {}

            response_data = asyncio.run(cls._process_photos(property_uid_list))

            for record in response_data:
                if record[1] == 200:
                    photos = record[0].get('photos', [])
                    for photo in photos:
                        if photo['propertyUid'] not in all_photos:
                            all_photos[photo['propertyUid']] = {'propertyUid': photo['propertyUid'], 'photos': []}

                        all_photos[photo['propertyUid']]['photos'].append(photo)

            if all_photos:
                df_photos = pd.DataFrame(list(all_photos.values()))
                df_photos.rename(columns={'uid': 'photo_uid', 'propertyUid': 'photos_propertyUid'}, inplace=True)

        except Exception as e:
            print(f'Exception at: get_photos(): {e}')

        # check dataframe is empty, if yes then make dataframe with empty values
        if df_photos.empty:
            df_photos = pd.DataFrame([{'photo_uid': None, 'photos_propertyUid': i, 'photos': []} for i in property_uid_list])

        return df_photos

    @classmethod
    def get_orders(cls, property_uid_list):
        df_orders = pd.DataFrame()
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            all_orders = []
            response_data = asyncio.run(cls._process_orders(property_uid_list))

            for record in response_data:
                if record[1] == 200:
                    all_orders.extend(record[0].get('orders', []))

            df_orders = pd.DataFrame(all_orders)
            df_orders.rename(columns={'uid': 'orderUid'}, inplace=True)
        except Exception as e:
            print(f'Exception at: get_orders(): {e}')
        return df_orders

    @classmethod
    def get_leads(cls, property_uid_list):
        df_leads = pd.DataFrame()
        try:
            if str(platform.system()).lower() == 'windows':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

            all_leads = []
            response_data = asyncio.run(cls._process_leads(property_uid_list=property_uid_list))

            for record in response_data:
                if record[1] == 200:
                    leads = record[0].get('leads', [])
                    if leads:
                        all_leads.extend(leads)

            df_leads = pd.DataFrame(all_leads)
            if not df_leads.empty:
                df_leads.rename(columns={'uid': 'leadUid'}, inplace=True)
                df_leads['checkInLocalDateTime'] = pd.to_datetime(df_leads['checkInLocalDateTime'])
                df_leads['checkOutLocalDateTime'] = pd.to_datetime(df_leads['checkOutLocalDateTime'])

        except Exception as e:
            print(f'Exception at: get_leads(): {e}')
        return df_leads

    @classmethod
    def get_property_description(cls, property_uid):
        df_prop_desc = pd.DataFrame()
        try:
            url = cls.create_url(f'property-descriptions?propertyUid={property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)
            if resp.status_code == 200:
                prop_desc = resp.json()['propertyDescriptions'][0]
                df_prop_desc = pd.DataFrame([prop_desc])
        except Exception as e:
            print('Exception at: get_property_description(): ', e)

        if df_prop_desc.empty:
            df_prop_desc = pd.DataFrame([{'name': '', 'shortSummary': '', 'summary': '', 'notes': '', 'access': '',
                                          'transit': '', 'interaction': '', 'neighbourhood': '', 'space': '',
                                          'houseManual': '', 'locale': '', 'propertyUid': ''}])

        df_prop_desc['propertyUid'] = property_uid
        df_prop_desc = df_prop_desc.add_prefix('prop_desc__')
        return df_prop_desc
    
    @classmethod
    def get_property_public_name(cls, property_uid):
        df_prop_desc = pd.DataFrame()
        try:
            url = cls.create_url(f'property-descriptions?propertyUid={property_uid}')
            resp = requests.get(url, headers=cls.HEADERS)
            if resp.status_code == 200:
                prop_desc = resp.json()['propertyDescriptions'][0]
                
        except Exception as e:
            print('Exception at: get_property_public_name(): ', e)
        return prop_desc['name']
    
    @classmethod
    def get_orders_by_lead(cls, lead_uid):
        status_code, msg, obj = 200, None, None
        try:
            url = cls.create_url(f'orders?leadUid={lead_uid}')
            resp = requests.get(url, headers=cls.HEADERS)
            if resp.status_code == 200:
                order = resp.json()['orders']
                msg = 'success'
            else:
                status_code = resp.status_code
                msg = resp.text
                
        except Exception as e:
            msg = str(e)
            status_code = 400
            print('Exception at: get_orders_by_lead(): ', e)
        return status_code, msg, order

    @classmethod
    def get_booked_dates(cls, property_uid, from_date, to_date):
        df_booked_dates = pd.DataFrame()
        booked_entries = []
        try:
            url = cls.create_url(f'property-calendar/{property_uid}?from={from_date}&to={to_date}&availabilityComments=true')
            resp = requests.get(url, headers=cls.HEADERS)

            if resp.status_code == 200:
                entries = resp.json()['calendar'].get('entries', [])

                for entry in entries:
                    temp = {'date': entry['date'], 'checkin': None, 'checkout': None}
                    temp.update(**entry.get('pricing'))
                    temp.update(**entry.get('availability'))
                    notes = temp['notes']
                    if notes:
                        for n in notes:
                            if n.startswith("CHECK_IN_BOOKING["):
                                temp['checkin'] = n.replace("CHECK_IN_BOOKING[uid=", "").replace("]", "")
                            elif n.startswith("CHECK_OUT_BOOKING[uid="):
                                temp['checkout'] = n.replace("CHECK_OUT_BOOKING[uid=", "").replace("]", "")

                        del temp['notes']

                    booked_entries.append(temp)

                df_booked_dates = pd.DataFrame(booked_entries)
                df_booked_dates = df_booked_dates.merge(df_booked_dates, left_on='checkin', right_on='checkout', how='inner')
                df_booked_dates = df_booked_dates[(df_booked_dates['checkin_x'].notnull()) & (df_booked_dates['checkout_y'].notnull())]
                df_booked_dates.rename(columns={'date_x': 'from', 'date_y': 'to'}, inplace=True)
                return df_booked_dates[['from', 'to']]
        except Exception as e:
            print('Exception at: Utils.get_booked_dates(): ', e)
        return df_booked_dates

    @classmethod
    def is_available(cls, property_uid, from_date, to_date):
        f = False
        try:
            l = cls.get_avail_prop_uids_from_to_date(property_uid_list=[property_uid], checkin=from_date, checkout=to_date)
            f = False if l else True
        except Exception as e:
            print('Exception at: check_availability(): ', e)
        return f

    @classmethod
    def mark_lead_as_booked(cls, lead_uid):
        status_code, msg, obj = 200, None, None
        try:
            url = cls.create_url(f'leads/{lead_uid}/mark-as-booked')
            resp = requests.post(url, headers=cls.HEADERS)
            if resp.status_code ==  200:
                obj = resp.json()
                msg = 'success'
            else:
                status_code = resp.status_code
                msg = resp.text
        except Exception as e:
            msg = str(e)
            status_code = 400
        return status_code, msg, obj
    
    @classmethod
    def create_success_transaction(cls, data):
        status_code, msg, obj = 200, None, None
        try:
            url = cls.create_url(f'transactions')
            payload = {
                    "manual": True,
                    "type": "SALE",
                    "status": "SUCCESS",
                    "fullPayment": True,
                    "transactionId": data['id'],
                    "orderUid": data['order_id']
                }
            resp = requests.post(url, json=payload, headers=cls.HEADERS)
            if resp.status_code ==  201:
                obj = resp.json()
                msg = 'success'
            else:
                status_code = resp.status_code
                msg = resp.text
        except Exception as e:
            msg = str(e)
            status_code = 400
        return status_code, msg, obj

    @classmethod
    def create_booking_request(cls, req_data, estimation_data):
        status_code, msg, obj = 200, None, None
        try:
            url = cls.create_url('leads')

            if req_data.get('phone_code'):
                phno = f"{req_data.get('phone_code')} {req_data.get('phone_number')}"
            else:
                phno = req_data.get('phone_number')

            curr_time = datetime.datetime.now().time().strftime('%H:%M')+':00'

            data = {
                "extraNotes": f"{estimation_data['coupon_code']} ({estimation_data['discount']})",

                "propertyUid": req_data.get('property_uid'),
                "source": 'HOSTFULLY_API',
                "status": 'NEW',
                "checkInLocalDate": req_data.get('checkin_date'),
                "checkOutLocalDate": req_data.get('checkout_date'),
                "agencyUid": cls.AGENCY_UID,

                "quoteOverrides": {
                    
                    "totalPrice": estimation_data['gross_total']
                },
                "guestInformation": {
                    "state": "",
                    "country": req_data.get('country'),
                    "adultCount": estimation_data['guests'],
                    "childrenCount": 0,
                    "petCount": 0,
                    "infantCount": 0,
                    "firstName": req_data.get('first_name'),
                    "lastName": req_data.get('last_name'),
                    "email": req_data.get('email'),
                    "phoneNumber": phno,
                    "cellPhoneNumber": phno,
                    "preferredLocale": "",
                    "arrivalLocalDateTime": f"{req_data.get('checkin_date')}T{curr_time}",
                    "departureLocalDateTime": f"{req_data.get('checkout_date')}T00:00:00",
                },
            }

            resp = requests.post(url, json=data, headers=cls.HEADERS)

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
    def delete_booking_request(cls, lead_uid):
        status_code, msg = 400, 'failed'
        try:
            url = cls.create_url(f'leads/{lead_uid}')
            resp = requests.delete(url, headers=cls.HEADERS)
            if resp.status_code == 204:
                status_code, msg = 200, 'success'
        except Exception as e:
            msg = str(e)
        return status_code, msg

    @classmethod
    def get_pricing_for_date(cls, property_uid_list, for_date, guests=1):
        try:
            if isinstance(for_date, datetime.date) or isinstance(for_date, datetime.datetime):
                for_date = for_date.strftime('%Y-%m-%d')

            df_quote = cls.get_quote(property_uid_list, from_date=for_date, to_date=for_date, guests=guests)
            df_quote['daily_rate_date'] = for_date
            # df_quote = df_quote[['propertyUid', 'date', 'total_price']]

            if not df_quote.empty:
                df_quote['daily_rate_date'] = pd.to_datetime(df_quote['daily_rate_date'])

            # df_quote.rename(columns={'date': 'dyna_price_date', 'total_price': 'dyna_price'}, inplace=True)
            return df_quote
        except Exception as e:
            print('Exception at Utils.get_pricing_for_date(): ', e)
            df_quote = pd.DataFrame()
            return df_quote

    @classmethod
    def get_quote(cls, property_uid_list, from_date, to_date, guests):
        all_quotes = []

        if isinstance(from_date, datetime.date) or isinstance(from_date, datetime.datetime):
            from_date = from_date.strftime('%Y-%m-%d')

        if isinstance(to_date, datetime.date) or isinstance(to_date, datetime.datetime):
            to_date = to_date.strftime('%Y-%m-%d')

        from_date = datetime.datetime.today().strptime('%Y-%m-%d') if not from_date else from_date
        to_date = datetime.datetime.today().strptime('%Y-%m-%d') if not to_date else to_date
        guests = 1 if not guests else guests

        fr = datetime.datetime.strptime(from_date, '%Y-%m-%d')
        to = datetime.datetime.strptime(to_date, '%Y-%m-%d')

        if fr == to:
            to_date = (to + datetime.timedelta(days=1)).strftime('%Y-%m-%d')

        if str(platform.system()).lower() == 'windows':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

        # Call bulk async quote processor
        response_data = asyncio.run(
            cls._process_quotes(property_uid_list, checkin_date=from_date, checkout_date=to_date, guests=guests)
        )

        for uid, (resp_data, status) in zip(property_uid_list, response_data):
            temp = {
                'propertyUid': None,'base_total':0.0,
                'cleaning_fee': 0.0, 'service_fee': 0.0, 'total_fee_amount': 0.0,
                'total_amount': 0.0, 'total_without_discount': 0.0,
                'currency': None, 'total_tax_amount': 0.0, 'total_price': 0.0,
                'length_of_stay': 0, 'service_fee_type': 'AMOUNT',
                'daily_rate_date': None if fr != to else from_date
            }

            if status in (200, 201):
                try:
                    quote = resp_data['quote']

                    temp.update({
                        'propertyUid': uid,
                        'currency': quote['currency'],
                        'total_tax_amount': quote['totalTaxAmount'],
                        'total_price': quote['totalPrice'],
                        'total_amount': quote['totalAmount'],
                        'total_without_discount': quote['totalWithoutDiscount'],
                        'length_of_stay': len(quote['rent']['rentBreakdowns'])
                    })

                    fees = quote['fees']
                    rent_net_price = quote['rent']['rentNetPrice']
                    if 'cleaningFee' in fees and fees['cleaningFee']:
                        temp['cleaning_fee'] = fees['cleaningFee'].get('grossPrice', 0.0)

                    if 'otherFees' in fees:
                        for i in fees['otherFees']:
                            if i['name'] == 'Service Fee':
                                temp['service_fee'] = i.get('grossPrice', 0.0)
                                break
                    temp['base_total'] = rent_net_price
                    temp['total_fee_amount'] = fees.get('totalFeeAmount', 0.0)

                except Exception as e:
                    print('exception in get_quote loop: ', e)

            all_quotes.append(temp)

        # create dataframe
        df_quote = pd.DataFrame(all_quotes)

        # average price calculation
        df_quote['avg_price'] = df_quote['total_price'] / df_quote['length_of_stay']
        df_quote['avg_price'] = df_quote['avg_price'].round(2)

        return df_quote

    # async methods
    @classmethod
    async def _process_photos(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = cls.create_url(f'/photos?propertyUid={uid}&_limit=1000')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_property_description(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = cls.create_url(f'/property-descriptions?propertyUid={uid}&_limit=1000')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_orders(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = cls.create_url(f'/orders?propertyUid={uid}&_limit=1000')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_leads(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = cls.create_url(f'/leads/?propertyUid={uid}&_limit=100000')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_property_amenities(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = cls.create_url(f'/amenities?propertyUid={uid}&_limit=1000')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_reviews(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = cls.create_url(f'/reviews?propertyUid={uid}&_limit=100000')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)
    @classmethod
    def has_changes(cls, instance, data: dict) -> bool:
        for field, new_value in data.items():
            old_value = getattr(instance, field, None)

            # Handle str-int mismatch
            if isinstance(old_value, int) and isinstance(new_value, str):
                try:
                    new_value = int(new_value)
                except ValueError:
                    pass

            # Handle None vs 0
            if old_value is None and new_value in (0, '0'):
                continue  # skip update if logically same

            if old_value != new_value:
                print(f"Change detected: {field} | Old: {old_value}, New: {new_value}")
                return True
        return False

    @classmethod
    def save_property(cls,properties):
        try:
            from datetime import datetime
            from apps.booking_engine.models import (PropertyModel,PropertyPhotoGallery,PropertyAddress,
                        PropertyAmenities,PropertyPricing,PropertyDescription,
                        PropertyReview,PropertyRules,BedTypes)
            from apps.booking_engine.services import PropertyService
            # incoming_uids = set()
            for property_obj in properties:
                property_uid = property_obj.get('property_uid')
                if not property_uid:
                    continue
                
                # incoming_uids.add(property_uid)
                prop_obj = PropertyModel.objects.filter(property_uid=property_uid).first()
                prop_data = {
                    'agency_uid': property_obj.get('agency_uid'),
                    'property_name': property_obj.get('name'),
                    'is_active': property_obj.get('is_active'),
                    'min_guests': int(property_obj.get('base_guests') or 0),
                    'max_guests': int(property_obj.get('max_guests') or 0),
                    'min_stay': int(property_obj.get('min_stay') or 0),
                    'max_stay': int(property_obj.get('max_stay') or 0),
                    'main_photo': property_obj.get('main_photo'),
                    'reviews_count': property_obj.get('reviews_count'),
                    'overall_reviews': property_obj.get('overall_reviews'),
                    'grouped_reviews': property_obj.get('grouped_reviews'),
                    'cancellation_policy':property_obj.get('cancellation_policy'),
                    'check_in_time_start':property_obj.get('check_in_time_start'),
                    'check_in_time_end':property_obj.get('check_in_time_end'),
                    'check_in_time_flexible':property_obj.get('check_in_time_flexible'),
                    'check_out_time':property_obj.get('check_out_time'),
                }

                if prop_obj:
                    if cls.has_changes(prop_obj, prop_data):
                        for field, value in prop_data.items():
                            setattr(prop_obj, field, value)
                        prop_obj.save()
                else:
                    prop_obj = PropertyModel.objects.create(property_uid=property_uid, **prop_data)

                # --- Photo Gallery ---
                existing_photo_uids = list(PropertyPhotoGallery.objects.filter(property_uid=prop_obj).values_list("photo_uid", flat=True))
                incoming_photo_uids = [photo.get("photo_uid") for photo in property_obj.get("other_photos", [])]
                if sorted(existing_photo_uids) != sorted(incoming_photo_uids):
                    PropertyPhotoGallery.objects.filter(property_uid=prop_obj).delete()
                    for photo in property_obj.get('other_photos', []):
                        PropertyPhotoGallery.objects.create(
                            property_uid=prop_obj,
                            photo_uid=photo.get('photo_uid'),
                            display_order=photo.get('display_order'),
                            original_img_url=photo.get('original_img_url'),
                            small_img_url=photo.get('small_img_url'),
                            medium_img_url=photo.get('medium_img_url'),
                            large_img_url=photo.get('large_img_url'),
                        )

                # --- Address ---
                address_data = {
                    'country': property_obj.get('country'),
                    'country_code': property_obj.get('country_code'),
                    'state': property_obj.get('state'),
                    'state_code': property_obj.get('state_code'),
                    'city': property_obj.get('city'),
                    'city_code': property_obj.get('city_code'),
                    'zipcode': property_obj.get('zipcode'),
                    'latitude': property_obj.get('lat'),
                    'langitude': property_obj.get('lng'),
                }
                address_obj, _ = PropertyAddress.objects.get_or_create(property_uid=prop_obj)
                if cls.has_changes(address_obj, address_data):
                    for field, value in address_data.items():
                        setattr(address_obj, field, value)
                    address_obj.save()

                # --- Pricing ---
                daily_rate_date = property_obj.get('daily_rate_date')
                daily_rate_date = daily_rate_date.timestamp() if isinstance(daily_rate_date, pd.Timestamp) else daily_rate_date
                pricing_data = {
                    'currency': property_obj.get('currency'),
                    'daily_rate': property_obj.get('daily_rate'),
                    'daily_rate_date': daily_rate_date,
                    'tax_rate': property_obj.get('tax_rate'),
                    'service_fee': property_obj.get('service_fee'),
                    'service_fee_type': property_obj.get('service_fee_type'),
                    'security_deposit': property_obj.get('security_deposit'),
                    'cleaning_fee': property_obj.get('cleaning_fee'),
                    'extra_guest_fee': property_obj.get('extra_guest_fee'),
                    'base_price': property_obj.get('daily_rate'),
                }
                pricing_obj, _ = PropertyPricing.objects.get_or_create(property_uid=prop_obj)
                if cls.has_changes(pricing_obj, pricing_data):
                    for field, value in pricing_data.items():
                        setattr(pricing_obj, field, value)
                    pricing_obj.save()

                # --- Description ---
                df_description = cls.get_property_description(property_uid=property_uid)
                if not df_description.empty:
                    desc_data = df_description.to_dict(orient='records')[0]
                    desc_fields = {
                        'short_summary': desc_data.get("prop_desc__shortSummary"),
                        'summary': desc_data.get("prop_desc__summary") or "",
                        'notes': desc_data.get("prop_desc__notes") or ""
                    }
                    desc_obj, _ = PropertyDescription.objects.get_or_create(property_uid=prop_obj)
                    if cls.has_changes(desc_obj, desc_fields):
                        for field, value in desc_fields.items():
                            setattr(desc_obj, field, value)
                        desc_obj.save()

                # --- Rules ---
                df_rules = cls.get_property_rules(property_uid=property_uid)
                if not df_rules.empty:
                    rules_data = {'rules': df_rules.to_dict(orient='records')[0].get('property_rules')}
                    rule_obj, _ = PropertyRules.objects.get_or_create(property_uid=prop_obj)
                    if cls.has_changes(rule_obj, rules_data):
                        for field, value in rules_data.items():
                            setattr(rule_obj, field, value)
                        rule_obj.save()

                # --- Bed Types ---
                bedtype_mapping = {
                    'kingBed': 'king_bed',
                    'queenBed': 'queen_bed',
                    'doubleBed': 'double_bed',
                    'singleBed': 'single_bed',
                    'sofaBed': 'sofa_bed',
                    'futonBed': 'futon_bed',
                    'floorMattress': 'floor_mattress',
                    'bunkBed': 'bunk_bed',
                    'toddlerBed': 'toddler_bed',
                    'crib': 'crib',
                    'hammockBed': 'hammock_bed',      
                    'waterBed': 'water_bed',
                    'couch': 'couch',
                    'airMattress': 'air_mattress'
                }

                rooms = cls.get_properties_rooms(property_uid=property_uid)
                aggregated_beds = defaultdict(int)
                for room in rooms:
                    for bed_type, count in room.get("bedCounts", {}).items():
                        aggregated_beds[bed_type] += count

                bedtype_data = {}
                for original_key, model_field in bedtype_mapping.items():
                    bedtype_data[model_field] = aggregated_beds.get(original_key, 0)

                bedtype_obj, _ = BedTypes.objects.get_or_create(property_uid=prop_obj)
                if cls.has_changes(bedtype_obj, bedtype_data):
                    for field, value in bedtype_data.items():
                        setattr(bedtype_obj, field, value)
                    bedtype_obj.save()        

                # --- Amenities ---
                df_amenities = cls.get_property_amenities(property_uid=property_uid)
                indoor = outdoor = family = extra = rules = None
                if not df_amenities.empty:
                    record = df_amenities.to_dict(orient='records')[0]
                    indoor = record.get('indoor')
                    outdoor = record.get('outdoor')
                    family = record.get('family')
                    extra = record.get("property_amenities", [])
                    rules = record.get("rules")

                # Calculate total bed count
                total_beds = sum(bedtype_data.values()) if bedtype_data else None

                # Create or update PropertyAmenities
                amenity_fields = {
                    'bedrooms': property_obj.get('bedrooms'),
                    'bathrooms': property_obj.get('bathrooms'),
                    'beds': property_obj.get('beds'),
                    'bed_count': total_beds,
                    'bed_type': bedtype_obj,  # ForeignKey reference
                    'indoor': indoor,
                    'outdoor': outdoor,
                    'family': family,
                    'extra': extra,
                    'rules': rules,
                }

                amenity_obj, _ = PropertyAmenities.objects.get_or_create(property_uid=prop_obj)
                if cls.has_changes(amenity_obj, amenity_fields):
                    for field, value in amenity_fields.items():
                        setattr(amenity_obj, field, value)
                    amenity_obj.save()


                # --- Reviews ---
                df_reviews = cls.get_property_reviews(property_uid=property_uid)
                if not df_reviews.empty:
                    PropertyReview.objects.filter(property_uid=prop_obj).delete()
                    for review in df_reviews.to_dict(orient='records')[0].get("property_reviews", []):
                        PropertyReview.objects.create(
                            property_uid=prop_obj,
                            lead_uid=review.get("leadUid"),
                            uid=review.get("uid"),
                            author=review.get("author"),
                            title=review.get("title"),
                            content=review.get("content"),
                            rating=review.get("rating"),
                            date=datetime.strptime(review.get("date"), "%Y-%m-%d").date() if review.get("date") else None,
                            source=review.get("source"),
                            private_feedback=review.get("privateFeedback")
                        )
            # After syncing all API properties, deactivate missing ones
            # PropertyModel.objects.exclude(property_uid__in=incoming_uids).update(is_active=False)
        except Exception as e:
            print('exception in storing data database: ', e)
            raise e
            
    @classmethod
    async def _process_custom_fees(cls, property_uid_list):
        async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
            tasks = []
            for uid in property_uid_list:
                url = cls.create_url(f'/fees?propertyUid={uid}')
                task = asyncio.create_task(cls.fetch_async(url, session))
                tasks.append(task)
            return await asyncio.gather(*tasks)

    @classmethod
    async def _process_quotes(cls, property_uid_list, checkin_date, checkout_date, guests=2):
        quote_url = cls.create_url('quotes')
        headers = cls.HEADERS

        async with aiohttp.ClientSession(headers=headers) as session:
            tasks = []
            for uid in property_uid_list:
                payload = {
                    "propertyUid": uid,
                    "checkInDate": checkin_date,
                    "checkOutDate": checkout_date,
                    "guests": guests,
                    "agencyUid": cls.AGENCY_UID
                }
                task = asyncio.create_task(session.post(quote_url, json=payload))
                tasks.append(task)

            responses = await asyncio.gather(*tasks)
            results = []

            for resp in responses:
                try:
                    data = await resp.json()
                    results.append((data, resp.status))
                except Exception as e:
                    results.append(({"error": str(e)}, 500))
            return results
        
    # creating webhooks for every lead id for getting update status of every booking
    

    @classmethod
    def get_properties_list(cls):
        property_query_set = PropertyModel.objects.filter(is_active=True)
        property_list = []
        for prop_obj in property_query_set:
            photo_galery_list = []
            photo_galery = PropertyPhotoGallery.objects.filter(property_uid__property_uid=prop_obj.property_uid)
            for photo_obj in photo_galery:
                photo_galery_list.append({
                        "photo_uid": photo_obj.photo_uid,
                        "property_uid": photo_obj.property_uid.property_uid,
                        "display_order": photo_obj.display_order,
                        "original_img_url": photo_obj.original_img_url,
                        "small_img_url": "",
                        "medium_img_url": photo_obj.medium_img_url,
                        "large_img_url": photo_obj.large_img_url
                    })
            property_address = PropertyAddress.objects.get(property_uid__property_uid = prop_obj.property_uid)
            property_amenities = PropertyAmenities.objects.get(property_uid__property_uid = prop_obj.property_uid)
            property_pricing = PropertyPricing.objects.get(property_uid__property_uid = prop_obj.property_uid)
            property_rooms_bedtypes = BedTypes.objects.filter(property_uid__property_uid = prop_obj.property_uid).first()
            property_list.append({
                "agency_uid": prop_obj.agency_uid,
                "property_uid": prop_obj.property_uid,
                "name": prop_obj.property_name,
                "country": property_address.country,
                "country_code": property_address.country_code,
                "state": property_address.state,
                "state_code": property_address.state_code,
                "city": property_address.city,
                "city_code": property_address.city_code,
                "zipcode": property_address.zipcode,
                "lat": property_address.latitude,
                "lng": property_address.langitude,
                "base_guests":prop_obj.min_guests,
                "max_guests":prop_obj.max_guests,
                "min_stay":prop_obj.min_stay,
                "max_stay":prop_obj.max_stay,
                "bedrooms": property_amenities.bedrooms,
                "bathrooms": property_amenities.bathrooms,
                "beds": property_amenities.beds,
                "currency": property_pricing.currency,
                "daily_rate": property_pricing.daily_rate,
                "daily_rate_date": property_pricing.daily_rate_date,
                "tax_rate":property_pricing.tax_rate,
                "service_fee": property_pricing.service_fee,
                "service_fee_type": property_pricing.service_fee_type,
                "security_deposit": property_pricing.security_deposit,
                "cleaning_fee": property_pricing.cleaning_fee,
                "extra_guest_fee": property_pricing.extra_guest_fee,
                "is_active": prop_obj.is_active,
                "main_photo": prop_obj.main_photo,
                "other_photos": photo_galery_list,
                "reviews_count": prop_obj.reviews_count,
                "overall_reviews": prop_obj.overall_reviews,
                "grouped_reviews": prop_obj.grouped_reviews,
                "rooms_bedtype":{"king_bed":property_rooms_bedtypes.king_bed if property_rooms_bedtypes else None,
                                 "queen_bed":property_rooms_bedtypes.queen_bed if property_rooms_bedtypes else None,
                                 "double_bed":property_rooms_bedtypes.double_bed if property_rooms_bedtypes else None,
                                 "single_bed":property_rooms_bedtypes.single_bed if property_rooms_bedtypes else None,
                                 "sofa_bed":property_rooms_bedtypes.sofa_bed if property_rooms_bedtypes else None
                                 }
            })
        return property_list

    ##############
    # OLD Code  #
    #############
    # @classmethod
    # def get_service_fees(cls, property_uid_list):
    #     d = {i: {'propertyUid': i, 'service_fee': 0, 'service_fee_type': None} for i in property_uid_list}
    #
    #     try:
    #         if str(platform.system()).lower() == 'windows':
    #             asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    #
    #         response_data = asyncio.run(cls._process_custom_fees(property_uid_list))
    #         for record in response_data:
    #             if record[1] == 200:
    #                 fees = record[0].get('fees', [])
    #                 for fee in fees:
    #                     if fee['propertyUid'] in d:
    #                         if str(fee['name']).lower() == 'service fee':
    #                             fee['amountType'] = 'PERCENT' if fee['amountType'] == 'TAX' else fee['amountType']
    #                             d[fee['propertyUid']].update({
    #                                 'service_fee': fee['amount'],
    #                                 'service_fee_type': fee['amountType']
    #                             })
    #
    #     except Exception as e:
    #         print(f'Exception at: get_service_fees(): {e}')
    #
    #     df_service_fees = pd.DataFrame(list(d.values()))
    #     return df_service_fees

    # @classmethod
    # def get_avg_period_price(cls, property_uid_list, from_date, to_date):
    #     from_date = datetime.date.today().strftime('%Y-%m-%d') if not from_date else from_date
    #     to_date = datetime.date.today().strftime('%Y-%m-%d') if not to_date else to_date
    #
    #     data = {}
    #     pricing_data = cls.get_pricing_for_period(property_uid_list=property_uid_list, from_date=from_date, to_date=to_date)
    #     for i in property_uid_list:
    #         temp = pricing_data.get(i, None)
    #         if temp:
    #             addition = sum(temp['pricing'].values())
    #             length = len(temp['pricing'].values())
    #             avg = addition / length if length else 0
    #             data[i] = avg
    #         else:
    #             data[i] = 0
    #
    #     data = pd.DataFrame(list(data.items()), columns=['propertyUid', 'avg_price'])
    #     data['avg_price'] = data['avg_price'].round(2)
    #     return data
    #
    # @classmethod
    # def get_pricing_for_period(cls, property_uid_list, from_date, to_date):
    #     all_pricing = {i: {'pricing': {}} for i in property_uid_list}
    #
    #     try:
    #         fr = datetime.datetime.strptime(from_date, '%Y-%m-%d')
    #         to = datetime.datetime.strptime(to_date, '%Y-%m-%d')
    #
    #         days = (to - fr).days
    #         days = 1 if days == 0 else days
    #
    #         for k, v in all_pricing.items():
    #             for_dt = fr.strftime('%Y-%m-%d')
    #             for j in range(1, days + 1):
    #                 all_pricing[k]['pricing'][for_dt] = 0
    #                 for_dt = (fr + datetime.timedelta(days=j)).strftime('%Y-%m-%d')
    #
    #         if str(platform.system()).lower() == 'windows':
    #             asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    #
    #         response_data = asyncio.run(
    #             cls._process_pricing_period(property_uid_list, from_date=from_date, to_date=to_date))
    #
    #         for record in response_data:
    #             if record[1] in (200, 201):
    #                 pricing_periods = record[0].get('pricingPeriods', [])
    #                 for pp in pricing_periods:
    #                     if pp['propertyUid'] in all_pricing:
    #                         if pp['date'] in all_pricing[pp['propertyUid']]['pricing']:
    #                             all_pricing[pp['propertyUid']]['pricing'][pp['date']] = pp['price']
    #
    #     except Exception as e:
    #         print(f'Exception at: Utils.get_pricing_for_period(): {e}')
    #     return all_pricing
    #
    #
    # @classmethod
    # def get_pricing_for_date(cls, property_uid_list, for_date):
    #     all_pricing = {i: {'propertyUid': i, 'date': for_date, 'price': None, 'minimumStay': None} for i in property_uid_list}
    #     try:
    #         if str(platform.system()).lower() == 'windows':
    #             asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    #
    #         response_data = asyncio.run(cls._process_pricing_period(property_uid_list, from_date=for_date, to_date=for_date))
    #
    #         for record in response_data:
    #             if record[1] in (200, 201):
    #                 pricing_periods = record[0].get('pricingPeriods', [])
    #                 for i in pricing_periods:
    #                     if i['propertyUid'] in all_pricing:
    #                         all_pricing[i['propertyUid']].update({'date': i['date'], 'price': i['price']})
    #
    #     except Exception as e:
    #         print(f'Exception at: get_pricing_for_date(): {e}')
    #
    #     df_pricing = pd.DataFrame(all_pricing.values())
    #     if not df_pricing.empty:
    #         df_pricing['date'] = pd.to_datetime(df_pricing['date'])
    #
    #     df_pricing.rename(columns={'date': 'dyna_price_date', 'price': 'dyna_price'}, inplace=True)
    #     return df_pricing
    #
    # @classmethod
    # async def _process_pricing_period(cls, property_uid_list, from_date, to_date):
    #     async with aiohttp.ClientSession(headers=cls.HEADERS) as session:
    #         tasks = []
    #         for uid in property_uid_list:
    #             url = cls.create_url(f'/pricing-periods?propertyUid={uid}&from={from_date}&to={to_date}')
    #             task = asyncio.create_task(cls.fetch_async(url, session))
    #             tasks.append(task)
    #         return await asyncio.gather(*tasks)

    
