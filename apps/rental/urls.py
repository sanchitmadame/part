from django.urls import path

from apps.rental import views
from apps.rental.webhooks.webhooks_booking_status import HostfullyWebhookBookingStatus

urlpatterns = [
    path("rental/properties/", views.PropertiesAPIView.as_view(), name='rental-properties'),
    path("rental/properties/search/", views.PropertiesSearchAPIView.as_view(), name='rental-properties-search'),
    path("rental/properties/<str:property_uid>/detail/", views.PropertiesDetailsAPIView.as_view(), name='rental-properties-details'),
    path("rental/properties/<str:property_uid>/calendar/", views.PropertyCalendarAPIView.as_view(), name='rental-properties-calendar'),
    path("rental/bookings-history/<str:email>/", views.BookingHistoryAPIView.as_view(), name='rental-bookings-history'),
    path("rental/booking-request/", views.BookingRequestAPIView.as_view(), name='rental-booking-request'),
    path("rental/transaction-request/", views.TransactionRequestAPIView.as_view(), name='rental-transaction-request'),
    path("rental/booking-availability/<str:property_uid>/", views.BookingAvailabilityAPIView.as_view(), name='rental-booking-availability'),
    path("rental/promocode-verification/<str:coupon_code>/", views.PromocodeVerificationAPIView.as_view(), name='rental-promocode-verification'),
    path("rental/billing-estimation/<str:property_uid>/", views.BillingEstimationAPIView.as_view(), name='rental-billing-estimation'),
    path("rental/random-hero-section/", views.RandomHeroSecAPIView.as_view(), name='rental-random-hero-section'),
    path("rental/is-guest/<str:email>/", views.IsGuestUserAPIView.as_view(), name='rental-is-guest'),
    path("rental/contact-us/", views.ContactUsDetailsAPIView.as_view(), name='rental-contact-us'),
    path("rental/contact-us-csv/", views.ContactUsDetailsCSVAPIView.as_view(), name='rental-contact-us-csv'),
    # path("internal/rental/cache/", views.CacheAPIView.as_view(), name='internal-rental-cache'),
    path("rental/properties/cities/", views.PropertiesCitiesAPIView.as_view(), name='rental-properties-cities'),
    path("rental/local/properties/", views.PropertiesAPIView.as_view(), name='rental-properties'),
    path('webhooks/hostfully/booking_status/', HostfullyWebhookBookingStatus.as_view(), name='hostfully_webhook_booking_status'),
    path('rental/checkout-gift/cities/', views.CheckoutGiftCities.as_view(), name='rental_gift_cities'),
    path('rental/checkout-gift/cities/<int:gift_id>/', views.CheckoutGiftCities.as_view()),
]
