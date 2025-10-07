from django.urls import path
from apps.cache_management.views import (cache_views)


urlpatterns = [
    path("rental/clear_rental_cache_data/",cache_views.ClearRentalCacheData.as_view()), #clear all rental caching data
    path("stays/landlord/clear_landlord_cache_data/",cache_views.ClearLandlordCacheData.as_view()), #clear all landlord caching data
    path("stays/landlord/cache-last-reset-view/",cache_views.CacheLastRestTime.as_view()), #clear all landlord caching data
]
