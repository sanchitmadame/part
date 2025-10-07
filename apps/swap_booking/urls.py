from django.urls import path

from apps.swap_booking.views import swapping_create
from apps.swap_booking.views import swap_booking_view
from apps.swap_booking.views import swap_booking_eligible_for_another_user


urlpatterns = [
    path('swapingview/', swapping_create.SwapBookingView.as_view(), name='swapingview'),
    path('swapingview/csv/',swapping_create.SwapBookingViewCSV.as_view()),
    path('getswapcoowner/', swapping_create.GetSwapCoowner.as_view(), name='getswapcoowner'),
    # User Approved Property View
    path('getuserapprovedpropertyview/', swapping_create.GetUserApprovedPropertyView.as_view()),
    # User A eligible for booking in swap
    path('bookingeligibleswap/', swap_booking_eligible_for_another_user.BookingEligibleSwapView.as_view()),
    # create booking for both user 
    path('createswapbooking/', swap_booking_view.CreateSwapBookingView.as_view()),
    path('swapbookingnumberupdate/', swapping_create.SwapBookingNumberUpdateView.as_view()),
]
