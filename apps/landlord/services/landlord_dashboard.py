
# from apps.landlord.utils.hostify_helpers import LandlordDashboardHelper
from apps.landlord.utils.hostfully_helpers import LandlordDashboardHelper


class LandlordDashboard:

    @classmethod
    def get_property_performance(cls, email, month, year):
        return LandlordDashboardHelper.get_property_performance(email=email, month=month, year=year)

    @classmethod
    def get_upcoming_monthly_payout(cls, month, year, email):
        return LandlordDashboardHelper.get_upcoming_monthly_payout(month=month, year=year, email=email)

    @classmethod
    def get_monthly_payout_by_year(cls, email, year):
        return LandlordDashboardHelper.get_monthly_payout_by_year(email=email, year=year)

    @classmethod
    def get_monthly_revenue_by_year(cls, email, year):
        return LandlordDashboardHelper.get_monthly_revenue_by_year(email=email, year=year)

    @classmethod
    def get_top_rated_properties(cls, month, year):
        return LandlordDashboardHelper.get_top_rated_properties(month, year)
