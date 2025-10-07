from apps.booking_engine.helpers.hostfully import Helper as HostfullyHelper


class PropertyService:

    @classmethod
    def get_properties(cls, for_date, source='hostfully'):
        properties =[]

        if source == 'hostfully':
            properties.extend(HostfullyHelper.get_properties(for_date=for_date))

        return properties

    @classmethod
    def get_filtered_properties(cls, location, checkin, checkout, guests, source='hostfully'):
        properties = []

        if source == 'hostfully':
            p = HostfullyHelper.get_filtered_properties(location=location, checkout=checkout, guests=guests, checkin=checkin)
            properties.extend(p)

        return properties

    @classmethod
    def get_property_details(cls, property_uid, for_date=None, source='hostfully'):
        properties = []

        if source == 'hostfully':
            p = HostfullyHelper.get_property_details(property_uid=property_uid, for_date=for_date)
            properties.append(p)

        return properties
    @classmethod
    def get_local_property_details(cls, property_uid, for_date=None,):
        return HostfullyHelper.get_local_property_details(property_uid=property_uid, for_date=for_date)
        

    @classmethod
    def get_property(cls, property_uid):
        return HostfullyHelper.get_property(property_uid=property_uid)

    @classmethod
    def get_booked_dates(cls, property_uid, from_date, to_date, source='hostfully'):

        if source == 'hostfully':
            data = HostfullyHelper.get_booked_dates(property_uid=property_uid, from_date=from_date, to_date=to_date)
            return data

    @classmethod
    def is_available(cls, property_uid, from_date, to_date):
        return HostfullyHelper.is_available(property_uid=property_uid, from_date=from_date, to_date=to_date)

    @classmethod
    def mark_lead_as_booked(cls, lead_uid):
        return HostfullyHelper.mark_lead_as_booked(lead_uid=lead_uid)
    
    @classmethod
    def get_orders_by_lead(cls, lead_uid):
        return HostfullyHelper.get_orders_by_lead(lead_uid=lead_uid)

    @classmethod
    def create_success_transaction(cls, data):
        return HostfullyHelper.create_success_transaction(data=data)

    @classmethod
    def create_booking_request(cls, req_data, estimation_data):
        return HostfullyHelper.create_booking_request(req_data, estimation_data)

    @classmethod
    def delete_booking_request(cls, lead_uid):
        return HostfullyHelper.delete_booking_request(lead_uid=lead_uid)

    @classmethod
    def get_estimation(cls, property_uid, guests, checkin_date, checkout_date, coupon_code=None):
        return HostfullyHelper.get_estimation(property_uid, guests, checkin_date, checkout_date, coupon_code)

    @classmethod
    def get_booking_history(cls, email, guest_emails, today, source='hostfully'):
        if source == 'hostfully':
            data = HostfullyHelper.get_booking_history(email=email, today=today, guest_emails=guest_emails)
            return data

    @classmethod
    def verify_rental_coupon(cls, coupon_code):
        return HostfullyHelper.verify_rental_coupon(coupon_code=coupon_code)
    @classmethod
    def get_property_list(cls):
        return HostfullyHelper.get_property_list()
