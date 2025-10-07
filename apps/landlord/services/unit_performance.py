
# from apps.landlord.utils.hostify_helpers import UnitPerformanceHelper
from apps.landlord.utils.hostfully_helpers import UnitPerformanceHelper, LandlordDashboardHelper


class UnitPerformance:

    @classmethod
    def get_upcoming_monthly_payout(cls, email, month, year, property_id):
        return UnitPerformanceHelper.get_upcoming_monthly_payout(email=email, month=month, year=year, property_uid=property_id)

    @classmethod
    def get_property_performance(cls, property_id: str, month: int, year: int, email: str):
        return UnitPerformanceHelper.get_property_performance(property_uid=property_id, month=month, year=year, email=email)

    @classmethod
    def get_net_revenue(cls, property_id):
        return UnitPerformanceHelper.get_net_revenue(property_id)

    @classmethod
    def get_property_nights_reserved(cls, property_id, year):
        return UnitPerformanceHelper.get_property_nights_reserved(property_id, year)

    @classmethod
    def get_bookings_availability(cls, email: str, property_id: str, month: int, year: int):
        return UnitPerformanceHelper.get_bookings_availability(email, property_id, month, year)

    @classmethod
    def get_property_reviews(cls, property_id):
        return UnitPerformanceHelper.get_property_reviews(property_id)


    @classmethod
    def get_landlord_bookings(cls, user_id, detailed_resp):
        return UnitPerformanceHelper.get_landlord_bookings(user_id, detailed_resp)

    @classmethod
    def create_landlord_booking(cls, data):
        return UnitPerformanceHelper.create_landlord_booking(data)
