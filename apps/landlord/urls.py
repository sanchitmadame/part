from django.urls import path

from apps.landlord.views import admin_views, user_views, unit_performance, landlord_dashboard

urlpatterns = [
    # Admin side urls
    path('stays/properties/', admin_views.PropertiesGetAPIView.as_view(), name='stay_properties'),
    path('stays/users/', admin_views.UsersGetAPIView.as_view(), name='stay_users'),
    # path('stays/landlord/owners/', admin_views.OwnersAPIView.as_view(), name='stay_landlord_owners'),
    path('stays/landlord/owners-all/', admin_views.AllOwnersAPIView.as_view(), name='stay_landlord_owners_all'),
    path('stays/landlord-properties/', admin_views.PropertyGetAPIView.as_view(), name='stay_landlord_properties'),
    path('stays/landlord-properties/mapped/', admin_views.MappedLandlordPropertiesAPIView.as_view(), name='stay_landlord_properties_mapped'),
    path('stays/account-manager-user/', admin_views.AccountManagerUserAPIView.as_view(), name='stay_landlord_account_manager_user'),
    path('stays/account-manager/mapped/', admin_views.MappedAccountManagerAPIView.as_view(), name='stay_landlord_account_manager_mapped'),
    path('stays/landlord-list/', admin_views.LandlordAPIView.as_view(), name='stay_landlord_account_manager_mapped'),
    path('stays/landlord-owners-list/', admin_views.AllLandlordOwnersAPIView.as_view(), name='stay_landlord_owners_list'),
    path('stays/account-manager-login/', admin_views.AccountManagerLoginAPIView.as_view(), name='stay_landlord_account_manager_login'),
    path('stays/account-manager-logout/', admin_views.AccountManagerLogoutAPIView.as_view(), name='stay_landlord_account_manager_logout'),
    path('stays/account-manager-landlord-list/', admin_views.AccountManagerLandlordAPIView.as_view(), name='stay_landlord_account_manager_landlord_list'),
    # path('stays/properties/unmapped/', admin_views.UnmappedPropertiesGetAPIView.as_view(), name='stay_unmapped_properties'),
    # path('stays/properties/mapped/', admin_views.MappedPropertiesAPIView.as_view(), name='stay_mapped_properties'),

    # User side urls
    path('stays/landlord/<int:user_id>/properties/', user_views.UserAssignedPropertiesAPIView.as_view(), name='stay_landlord_properties'),
    path('stays/property/<str:listing_id>/bookings/', user_views.PropertyBookingsAPIView.as_view(), name='stay_property_bookings'),
    path('stays/property/<str:listing_id>/transactions/', user_views.PropertyTransactionsAPIView.as_view(), name='stay_property_transactions'),
    path('stays/landlord/<int:user_id>/properties/details/', user_views.UserPropertyDetailsAPIView.as_view(), name='stay_landlord_properties_details'),
    # path('stays/landlord/<int:user_id>/properties-details/', user_views.UserPropertyDetailsGetAPIView.as_view(), name='stay_landlord_properties_details'),
    # path('stays/property/<str:listing_id>/properties-bookings/', user_views.PropertyBookingsGetAPIView.as_view(), name='stay_property_bookings'),
    path('stays/property/<str:listing_id>/properties-booking-on-hold/', user_views.BookingOnHoldCheck.as_view(), name='stay_property_bookings'),

    # Unit/Property Performance Dashboard
    path('stays/property-performance/<str:listing_id>/', unit_performance.PropertyPerformanceAPIView.as_view(), name='stay_property_performance'),
    path('stays/property/<str:listing_id>/net-revenue/', unit_performance.NetRevenueAPIView.as_view(), name='stay_property_net_revenue'),
    path('stays/property/<str:listing_id>/nights-reserved/', unit_performance.PropertyNightsReservedAPIView.as_view(), name='stay_property_nights_reserved'),
    path('stays/property/<str:listing_id>/bookings-availability/<int:user_id>/', unit_performance.BookingsAvailabilityAPIView.as_view(), name='stay_property_bookings_availability'),
    path('stays/property/<str:listing_id>/reviews/', unit_performance.PropertyReviewsAPIView.as_view(), name='stay_property_reviews'),
    path('stays/landlord/bookings/', unit_performance.LandlordBookingAPIView.as_view(), name='stay_landlord_bookings'),
    path('stays/landlord/<int:user_id>/upcoming-monthly-payout/<str:listing_id>/', unit_performance.UpcomingMonthlyPayoutByPropertyAPIView.as_view(), name='stay_upcomming_monthly_payout_by_property'),

    # Landlord-Dashboard
    path('stays/landlord/<int:user_id>/property-performance/', landlord_dashboard.LandlordPropertyPerformanceAPIView.as_view(), name='stay_landlord_property_performance'),
    path('stays/landlord/<int:user_id>/upcoming-monthly-payout/', landlord_dashboard.UpcomingMonthlyPayoutAPIView.as_view(), name='stay_upcomming_monthly_payout'),
    path('stays/landlord/<int:user_id>/monthly-payouts-by-year/', landlord_dashboard.MonthlyPayoutsByYearAPIView.as_view(), name='stay_monthly_payouts_by_year'),
    path('stays/landlord/<int:user_id>/monthly-revenue-by-year/', landlord_dashboard.MonthlyRevenueByYearAPIView.as_view(), name='stay_monthly_revenue_by_year'),
    path('stays/top-rated-properties/', landlord_dashboard.TopRatedPropertiesAPIView.as_view(), name='stay_top_rated_properties'),
    path('stays/landlord/update-property-booking-status/', user_views.UpdatePropertyBookingStatus.as_view(), name='update_booking_status'),
]
