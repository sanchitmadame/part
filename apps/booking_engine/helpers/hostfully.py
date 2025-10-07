import datetime

import numpy as np

from apps.booking_engine.extras import get_country_name
from apps.booking_engine.utils.hostfully import Utils
from apps.booking_engine.datamodels import (
    PMSProperty, PMSPropertyPhoto, PMSPropertyDetail, PMSPropertyReviews, PMSPropertyRules, PMSPropertyAmenities,
    BookingHistory
)
from apps.referral.models import Coupon
from apps.booking_engine.models import PropertyModel,PropertyPhotoGallery,PropertyAddress,PropertyAmenities,PropertyPricing,PropertyDescription,PropertyReview,PropertyRules,BedTypes

class Helper:

    @classmethod
    def _add_other_photos(cls, pms_properties):
        try:
            for prop in pms_properties:
                other_photos = []
                if not type(prop.other_photos) is type:
                    for ph in prop.other_photos:
                        d = {v: ph.get(k, "") for k, v in KeyMappings.PROPERTY_IMAGE.items()}
                        temp = PMSPropertyPhoto(**d)
                        other_photos.append(temp)

                prop.other_photos = other_photos
        except Exception as e:
            print('Exception at: Helper._add_other_photos(): ', e)

        return pms_properties

    @classmethod
    def _add_reviews(cls, pms_properties):
        try:
            for prop in pms_properties:
                reviews = []
                if not type(prop.property_reviews) is type:
                    for rev in prop.property_reviews:
                        d = {v: rev.get(k, "") for k, v in KeyMappings.PROPERTY_REVIEWS.items()}
                        temp = PMSPropertyReviews(**d)
                        reviews.append(temp)

                prop.property_reviews = reviews
        except Exception as e:
            print('Exception at: Helper._add_reviews(): ', e)
        return pms_properties

    @classmethod
    def _add_rules(cls, pms_properties):
        try:
            for prop in pms_properties:
                property_rules = []
                if not type(prop.property_rules) is type:
                    for rev in prop.property_rules:
                        d = {v: rev.get(k, "") for k, v in KeyMappings.PROPERTY_RULES.items()}
                        temp = PMSPropertyRules(**d)
                        property_rules.append(temp)

                prop.property_rules = property_rules
        except Exception as e:
            print('Exception at: Helper._add_rules(): ', e)
        return pms_properties

    @classmethod
    def _add_amenities(cls, pms_properties):
        try:
            for prop in pms_properties:
                property_amenities = []
                if not type(prop.property_amenities) is type:
                    for rev in prop.property_amenities:
                        d = {v: rev.get(k, "") for k, v in KeyMappings.PROPERTY_AMENITIES.items()}
                        temp = PMSPropertyAmenities(**d)
                        property_amenities.append(temp)

                prop.property_amenities = property_amenities
        except Exception as e:
            print('Exception at: Helper._add_amenities(): ', e)
        return pms_properties

    @classmethod
    def get_properties(cls, for_date=None):
        try:
            df_properties = Utils.get_properties(for_date=for_date)
            df_properties.rename(columns=KeyMappings.PROPERTY, inplace=True)
            columns = list(KeyMappings.PROPERTY.values())
            df_properties = df_properties[columns]
            # print(df_properties.to_dict(orient='records'))
            pms_properties = [PMSProperty(**i) for i in df_properties.to_dict(orient='records')]
            for i in pms_properties:
                i.country = get_country_name(i.country_code)

            pms_properties = cls._add_other_photos(pms_properties=pms_properties)

            return PMSProperty.objects_to_dicts(pms_properties)

        except Exception as e:
            print(f"Exception at: Helper.get_properties(): {e}")
        return []

    @classmethod
    def get_filtered_properties(cls, location, guests, checkin, checkout):
        try:
            df_properties = Utils.get_filtered_properties(location=location, checkin=checkin, checkout=checkout, guests=guests)
            df_properties.rename(columns=KeyMappings.PROPERTY, inplace=True)
            # df_properties.rename(columns={'avg_price': 'daily_rate'}, inplace=True)
            df_properties.rename(columns={
                "currency_x": "currency",
                "daily_rate_date_x": "daily_rate_date",
                "cleaning_fee_x": "cleaning_fee",
                "service_fee_x": "service_fee",
                "service_fee_type_x": "service_fee_type",
            }, inplace=True)
            columns = list(KeyMappings.PROPERTY.values())

            df_properties = df_properties[columns]
            # print(df_properties.columns)
            df_properties.replace([np.nan, np.inf, -np.inf], None, inplace=True)
            pms_properties = [PMSProperty(**i) for i in df_properties.to_dict(orient='records')]
            
            for i in pms_properties:
                i.country = get_country_name(i.country_code)

            # pms_properties = cls._add_other_photos(pms_properties=pms_properties)

            return PMSProperty.objects_to_dicts(pms_properties)

        except Exception as e:
            print(f"Exception at: Helper.get_filtered_properties(): {e}")
        return []

    @classmethod
    def get_property_details(cls, property_uid, for_date):
        try:
            df_prop_detail = Utils.get_property_details(property_uid=property_uid, for_date=for_date)
            if df_prop_detail.empty:
                return {}

            columns_k_v = KeyMappings.PROPERTY.copy()
            columns_k_v.update(KeyMappings.PROPERTY_DETAILS)

            df_prop_detail.rename(columns=columns_k_v, inplace=True)
            columns = list(columns_k_v.values())

            df_prop_detail = df_prop_detail[columns]

            pms_property_details = [PMSPropertyDetail(**i) for i in df_prop_detail.to_dict(orient='records')]

            for i in pms_property_details:
                i.country = get_country_name(i.country_code)

            pms_property_details = cls._add_other_photos(pms_properties=pms_property_details)
            pms_property_details = cls._add_reviews(pms_properties=pms_property_details)
            pms_property_details = cls._add_rules(pms_properties=pms_property_details)
            pms_property_details = cls._add_amenities(pms_properties=pms_property_details)

            data = pms_property_details[0].to_dict()
            empty_types = {k: None for k, v in data.items() if type(v) == type}
            data.update(empty_types)

            return data
        except Exception as e:
            print(f"Exception at: Helper.get_property_details(): {e}")

        return PMSPropertyDetail().to_dict()
    @classmethod
    def get_local_property_details(cls, property_uid, for_date):
        property_list = []
        prop_obj = PropertyModel.objects.get(property_uid=property_uid,is_active=True)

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
        property_descroption = PropertyDescription.objects.get(property_uid__property_uid = prop_obj.property_uid)
        property_rules = PropertyRules.objects.get(property_uid__property_uid = prop_obj.property_uid)
        property_review = PropertyReview.objects.filter(property_uid__property_uid = prop_obj.property_uid)
        property_rooms_bedtypes = BedTypes.objects.filter(property_uid__property_uid = prop_obj.property_uid).first()
        prop_review_list = []
        for prop_review in property_review:
            prop_review_list.append({
                "property_uid": prop_review.property_uid.property_uid,
                "lead_uid": prop_review.lead_uid,
                "uid": prop_review.uid,
                "author": prop_review.author,
                "title": prop_review.title,
                "content": prop_review.content,
                "rating": prop_review.rating,
                "date": prop_review.date,
                "source": prop_review.source,
                "private_feedback": prop_review.private_feedback,
            })
        property_list.append({
            "agency_uid": prop_obj.agency_uid,
            "property_uid": prop_obj.property_uid,
            "name": prop_obj.property_name,
            "cancellation_policy":prop_obj.cancellation_policy,
            "check_in_time_start":prop_obj.check_in_time_start,
            "check_in_time_end":prop_obj.check_in_time_end,
            "check_in_time_flexible":prop_obj.check_in_time_flexible,
            "check_out_time":prop_obj.check_out_time,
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
            "short_summary": property_descroption.short_summary,
            "summary": property_descroption.summary,
            "notes": property_descroption.notes,
            "property_rules": property_rules.rules,
            "property_reviews": prop_review_list,
            "property_amenities":property_amenities.extra,
            "rooms_bedtype":{"king_bed":property_rooms_bedtypes.king_bed if property_rooms_bedtypes else None,
                             "queen_bed":property_rooms_bedtypes.queen_bed if property_rooms_bedtypes else None,
                             "double_bed":property_rooms_bedtypes.double_bed if property_rooms_bedtypes else None,
                             "single_bed":property_rooms_bedtypes.single_bed if property_rooms_bedtypes else None,
                             "sofa_bed":property_rooms_bedtypes.sofa_bed if property_rooms_bedtypes else None,
                             "futon_bed":property_rooms_bedtypes.futon_bed if property_rooms_bedtypes else None,
                             "floor_mattress":property_rooms_bedtypes.floor_mattress if property_rooms_bedtypes else None,
                             "bunk_bed":property_rooms_bedtypes.bunk_bed if property_rooms_bedtypes else None,
                             "toddler_bed":property_rooms_bedtypes.toddler_bed if property_rooms_bedtypes else None,
                             "crib":property_rooms_bedtypes.crib if property_rooms_bedtypes else None,
                             "hammock":property_rooms_bedtypes.hammock_bed if property_rooms_bedtypes else None,
                             "watter_bed":property_rooms_bedtypes.water_bed if property_rooms_bedtypes else None,
                             "couch":property_rooms_bedtypes.couch if property_rooms_bedtypes else None,
                             "air_mattress":property_rooms_bedtypes.air_mattress if property_rooms_bedtypes else None,
                             }
        })
        return property_list

    @classmethod
    def get_booked_dates(cls, property_uid, from_date, to_date):
        try:
            df_booked_dates = Utils.get_booked_dates(property_uid=property_uid, from_date=from_date, to_date=to_date)
            if df_booked_dates.empty:
                return {}
            return df_booked_dates.to_dict(orient='records')
        except Exception as e:
            print('Exception at: Helper.get_booked_dates(): ', e)
        return {}

    @classmethod
    def is_available(cls, property_uid, from_date, to_date):
        return Utils.is_available(property_uid=property_uid, from_date=from_date, to_date=to_date)

    @classmethod
    def create_booking_request(cls, req_data, estimation_data):
        return Utils.create_booking_request(req_data, estimation_data)

    @classmethod
    def mark_lead_as_booked(cls, lead_uid):
        return Utils.mark_lead_as_booked(lead_uid=lead_uid)
    
    @classmethod
    def get_orders_by_lead(cls, lead_uid):
        return Utils.get_orders_by_lead(lead_uid=lead_uid)
    
    @classmethod
    def create_success_transaction(cls, data):
        return Utils.create_success_transaction(data=data)

    @classmethod
    def delete_booking_request(cls, lead_uid):
        return Utils.delete_booking_request(lead_uid=lead_uid)

    @classmethod
    def get_property(cls, property_uid):
        return Utils.get_property(property_uid=property_uid)

    @classmethod
    def get_estimation(cls, property_uid, guests, checkin_date, checkout_date, coupon_code=None):
        d = {
            'from': '', 'to': '',
            'guests': 0, 'nights': 0,
            'currency': '', 'daily_rate': 0,
            'cleaning_fee': 0, 'service_fee': 0,
            'sub_total': 0, 'discount': 0, 'coupon_code': None,
            'base_total': 0, 'gross_total': 0, 'gross_total_from_quote': 0
        }

        property_data = Utils.get_property(property_uid=property_uid)
        if property_data:
            checkin_date = datetime.datetime.strptime(checkin_date, '%Y-%m-%d').date()
            checkout_date = datetime.datetime.strptime(checkout_date, '%Y-%m-%d').date()
            
            if checkout_date < checkin_date:
                raise ValueError('Invalid period, checkout should be greater than checkin date.')
            lead_time_hours = property_data.get('availability', {}).get('bookingLeadTime', 0)
            lead_time_days = (lead_time_hours + 23) // 24
            min_allowed_checkin = datetime.date.today() + datetime.timedelta(days=lead_time_days)

            if checkin_date < min_allowed_checkin:

                raise ValueError(f"This property requires advance booking. The earliest check-in date allowed is {min_allowed_checkin.isoformat()}.Please adjust your dates.")
            # fetching avg-price of property
            df_avg_price = Utils.get_quote(
                [property_uid],
                from_date=checkin_date.strftime('%Y-%m-%d'),
                to_date=checkout_date.strftime('%Y-%m-%d'),
                guests=guests
            )

            data_avg_price = df_avg_price.to_dict(orient='records')
            # print(data_avg_price)
            if data_avg_price:
                data_avg_price = data_avg_price[0]
                property_data.update(data_avg_price)
                number_of_nights = property_data['length_of_stay']
            else:
                number_of_nights = (checkout_date - checkin_date).days

            service_fee = property_data['service_fee']

            cleaning_fee = property_data['cleaning_fee']

            # avg_price = property_data['total_price'] - (service_fee + cleaning_fee)
            # avg_price = avg_price / number_of_nights

            # base_total = avg_price * number_of_nights

            # gross_total = base_total + service_fee + cleaning_fee
            avg_price = property_data['base_total'] / number_of_nights
            gross_total = property_data['total_price']
            base_total = property_data['base_total']
            if coupon_code:
                coupon = cls.verify_rental_coupon(coupon_code=coupon_code)
                if coupon:
                    discount = 0.0
                    if str(coupon.ctype).lower() in ['fix', 'fixed']:
                        discount = coupon.value
                    elif str(coupon.ctype).lower() in ['percent', 'percentage']:
                        discount = (coupon.value/100) * base_total

                    # sub_total = base_total - discount
                    gross_total = gross_total - discount

                    d.update({'discount': discount, 'coupon_code': coupon_code})

            # gross_total = sub_total + service_fee + pricing['cleaningFee']

            d.update({
                'from': checkin_date.strftime('%A, %d %B %Y'), 'to': checkout_date.strftime('%A, %d %B %Y'),
                'guests': guests, 'nights': number_of_nights,
                'currency': property_data['currency'], 'daily_rate': avg_price,
                'cleaning_fee': cleaning_fee, 'service_fee': service_fee,
                'base_total': int(base_total), 'gross_total': int(gross_total), 'sub_total': int(gross_total),
                'gross_total_from_quote': property_data['total_price']
            })

        return d

    @classmethod
    def get_booking_history(cls, email, today, guest_emails):
        df_booking_history = Utils.get_booking_history(email, today, guest_emails=guest_emails)

        df_booking_history = df_booking_history[df_booking_history['status'].isin(['CLOSED', 'BOOKED', 'CANCELLED'])]

        df_booking_history['checkInLocalDateTime'] = df_booking_history['checkInLocalDateTime'].dt.strftime('%Y-%m-%d')
        df_booking_history['checkOutLocalDateTime'] = df_booking_history['checkOutLocalDateTime'].dt.strftime('%Y-%m-%d')

        df_booking_history.rename(columns=KeyMappings.BOOKING_HISTORY, inplace=True)
        df_booking_history = df_booking_history[list(KeyMappings.BOOKING_HISTORY.values())]
        booking_history_list = [BookingHistory(**i) for i in df_booking_history.to_dict(orient='records')]

        for i in booking_history_list:
            i.property_country = get_country_name(i.property_country)

        return BookingHistory.objects_to_dicts(booking_history_list=booking_history_list)

    @classmethod
    def verify_rental_coupon(cls, coupon_code):
        coupon = Coupon.objects.filter(code=coupon_code).first()

        if coupon:
            today = datetime.date.today()

            if coupon.product and coupon.product.product_name.lower() != "rental":
                return None

            if not (coupon.start_date <= today <= coupon.end_date):
                return None

            return coupon
        else:
            return None
    @classmethod
    def get_property_list(cls):
        return Utils.get_properties_list()
        


class KeyMappings:

    PROPERTY = {
        "agencyUid": "agency_uid",
        "uid": "property_uid",
        "name": "name",
        "address__countryCode": "country_code",
        "address__state": "state",
        "address__city": "city",
        "address__zipCode": "zipcode",
        "address__latitude": "lat",
        "address__longitude": "lng",
        "availability__baseGuests": "base_guests",
        "availability__maxGuests": "max_guests",
        "availability__minimumStay": "min_stay",
        "availability__maximumStay": "max_stay",
        "availability__checkInTimeStart": "check_in_time_start",
        "availability__checkInTimeEnd": "check_in_time_end",
        "availability__checkInTimeEndFlexible": "check_in_time_flexible",
        "availability__checkOutTime": "check_out_time",
        "bedrooms": "bedrooms",
        "bathrooms": "bathrooms",
        "beds": "beds",
        "pictureLink": "main_photo",
        "photos": "other_photos",
        "isActive": "is_active",
        "cancellationPolicy":"cancellation_policy",
        "pricing__currency": "currency",
        "daily_rate_date": "daily_rate_date",
        "total_price": "daily_rate",
        # "pricing__dailyRate": "daily_rate",

        "pricing__taxRate": "tax_rate",
        "pricing__securityDeposit": "security_deposit",
        "pricing__cleaningFee": "cleaning_fee",
        "pricing__extraGuestFee": "extra_guest_fee",
        "service_fee": "service_fee",
        "service_fee_type": "service_fee_type",
        "grouped_reviews": "grouped_reviews",
        "overall_reviews": "overall_reviews",
        "reviews_count": "reviews_count"
    }

    PROPERTY_IMAGE = {
        "uid": "photo_uid",
        "propertyUid": "property_uid",
        "displayOrder": "display_order",
        "originalImageUrl": "original_img_url",
        # "": "small_img_url",
        "mediumScaleImageUrl": "medium_img_url",
        "largeScaleImageUrl": "large_img_url"
    }

    PROPERTY_DETAILS = {
        "prop_desc__name": "name",
        "prop_desc__shortSummary": "short_summary",
        "prop_desc__summary": "summary",
        "prop_desc__notes": "notes",
        "prop_desc__access": "access",
        "prop_desc__transit": "transit",
        "prop_desc__interaction": "interaction",
        "prop_desc__neighbourhood": "neighbourhood",
        "prop_desc__space": "space",
        "prop_desc__houseManual": "house_manual",
        "prop_desc__locale": "locale",
        "prop_desc__propertyUid": "property_uid",
        "property_reviews": "property_reviews",
        "property_amenities": "property_amenities",
        "property_rules": "property_rules",
    }

    PROPERTY_REVIEWS = {
        "uid": "uid",
        "author": "author",
        "title": "title",
        "content": "content",
        "rating": "rating",
        "date": "date",
        "propertyUid": "property_uid",
        "leadUid": "lead_uid",
        "source": "source",
        "privateFeedback": "private_feedback"
    }

    PROPERTY_RULES = {
        "uid": "uid",
        "rule": "rule",
        "description": "description",
        "propertyUid": "property_uid",
    }

    PROPERTY_AMENITIES = {
        "uid": "uid",
        "amenity": "amenity",
        "category": "category",
        "description": "description",
        "propertyUid": "property_uid",
    }

    BOOKING_HISTORY = {
        "uid": "property_uid",
        "orderUid": "order_uid",
        "leadUid": "lead_uid",
        "rent": "rent",
        "name": "property_name",
        "pictureLink": "property_image",
        "beds": "beds",
        "bedrooms": "bedrooms",
        "bathrooms": "bathrooms",
        "amenities": "amenities",
        "status": "status",
        "bookedUtcDateTime": "booking_date",
        "checkInLocalDateTime": "checkin_date",
        "checkOutLocalDateTime": "checkout_date",
        "custom_status": "custom_status",
        "email": "email",
        "firstName": "first_name",
        "lastName": "last_name",
        "adultCount": "number_of_adults",
        "phoneNumber": "phone_number",
        "currency": "currency",
        "totalAmount": "total_bill_amount",
        "totalTaxesAmount": "total_taxes_amount",
        "channelCommission": "channel_commission",
        "source": "source",
        "nights_count": "nights_count",
        "address__city": "property_city",
        "address__state": "property_state",
        "address__countryCode": "property_country",
        "address__latitude": "lat",
        "address__longitude": "lng",
    }
