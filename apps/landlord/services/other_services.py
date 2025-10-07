
from apps.landlord.utils.hostfully_helpers import OtherHelper


class OthersServices:

    @classmethod
    def get_user_properties(cls, email):
        return OtherHelper.get_user_properties(email=email)

    @classmethod
    def get_properties_with_avg_reviews(cls, email=None):
        return OtherHelper.get_properties_with_avg_reviews(email=email)

    @classmethod
    def get_property_transactions(cls, property_id):
        return OtherHelper.get_property_transactions(property_uid=property_id)

    @classmethod
    def get_bookings(cls, property_id):
        return OtherHelper.get_bookings(property_uid=property_id)

    @classmethod
    def get_hold_bookings(cls, property_id, start_date, end_date):
        return OtherHelper.get_hold_bookings(property_uid=property_id, start_date=start_date, end_date=end_date)
