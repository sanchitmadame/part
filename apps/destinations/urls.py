from django.urls import path

from apps.destinations.views import masterviews
from apps.destinations.views import destinationviews
from apps.destinations.views import othervaluesviews

urlpatterns = [

    # master-views
    path('things-to-do-tag/', masterviews.ThingsToDoTagAPIView.as_view(), name='things_to_do_tag'),
    path('things-to-do-tag/<int:pk>/', masterviews.ThingsToDoTagAPIView.as_view(), name='things_to_do_tag'),
    path('things-to-do-tag/csv/', masterviews.ThingsToDoTagCSVAPIView.as_view(), name='things_to_do_tag_csv'),

    path('weather-type/', masterviews.WeatherTypeAPIView.as_view(), name='weather_type'),
    path('weather-type/<int:pk>/', masterviews.WeatherTypeAPIView.as_view(), name='weather_type'),
    path('weather-type/csv/', masterviews.WeatherTypeCSVAPIView.as_view(), name='weather_type_csv'),

    path('transportation-type/', masterviews.TransportationTypeAPIView.as_view(), name='transportation_type'),
    path('transportation-type/<int:pk>/', masterviews.TransportationTypeAPIView.as_view(), name='transportation_type'),
    path('transportation-type/csv/', masterviews.TransportationTypeCSVAPIView.as_view(), name='transportation_type_csv'),

    # destination-views
    path('luxury-destination/', destinationviews.LuxuryDestinationAPIView.as_view(), name='luxury_destination'),
    path('luxury-destination/csv/', destinationviews.LuxuryDestinationCSVAPIView.as_view(), name='luxury_destination_csv'),
    path('luxury-destination/<int:pk>/', destinationviews.LuxuryDestinationAPIView.as_view(), name='luxury_destination'),
    path('luxury-destination/<str:slug>/', destinationviews.LuxuryDestinationAPIView.as_view(), name='luxury_destination'),

    path('luxury-destination-prop/', destinationviews.LuxuryDestinationPropertyAPIView.as_view(), name='luxury_destination_prop'),
    path('luxury-destination-prop/<int:pk>/', destinationviews.LuxuryDestinationPropertyAPIView.as_view(), name='luxury_destination_prop'),

    path('luxury-destination-transport/', destinationviews.LuxuryDestinationTransportAPIView.as_view(), name='luxury_destination_transport'),
    path('luxury-destination-transport/<int:pk>/', destinationviews.LuxuryDestinationTransportAPIView.as_view(), name='luxury_destination_transport'),

    path('all-about-destination/', destinationviews.AllAboutDestinationAPIView.as_view(), name='all_about_destination'),
    path('all-about-destination/<int:pk>/', destinationviews.AllAboutDestinationAPIView.as_view(), name='all_about_destination'),

    path('city-gallery/', destinationviews.CityGalleryAPIView.as_view(), name='city_gallery'),
    path('city-gallery/<int:pk>/', destinationviews.CityGalleryAPIView.as_view(), name='city_gallery'),

    path('essential-things-to-do/', destinationviews.EssentialThingsToDoAPIView.as_view(), name='essential_things_to_do'),
    path('essential-things-to-do/<int:pk>/', destinationviews.EssentialThingsToDoAPIView.as_view(), name='essential_things_to_do'),

    path('essential-things-tag/', destinationviews.EssentialThingsTagsAPIView.as_view(), name='essential_things_tag'),
    path('essential-things-tag/<int:pk>/', destinationviews.EssentialThingsTagsAPIView.as_view(), name='essential_things_tag'),

    # other-values-views
    path('real-estate-index/', othervaluesviews.RealEstateIndexAPIView.as_view(), name='real_estate_index'),
    path('real-estate-index/<int:pk>/', othervaluesviews.RealEstateIndexAPIView.as_view(), name='real_estate_index'),

    path('avg-rental-yield/', othervaluesviews.AverageRentalYieldAPIView.as_view(), name='avg_rental_yield'),
    path('avg-rental-yield/<int:pk>/', othervaluesviews.AverageRentalYieldAPIView.as_view(), name='avg_rental_yield'),

    path('property-appreciation/', othervaluesviews.PropertyAppreciationAPIView.as_view(), name='property_appreciation'),
    path('property-appreciation/<int:pk>/', othervaluesviews.PropertyAppreciationAPIView.as_view(), name='property_appreciation'),

    path('price-to-rent-ratio/', othervaluesviews.PriceToRentRatioAPIView.as_view(), name='price_to_rent_ratio'),
    path('price-to-rent-ratio/<int:pk>/', othervaluesviews.PriceToRentRatioAPIView.as_view(), name='price_to_rent_ratio'),

    path('get-luxury-dest-props/<int:luxury_dest_id>/', destinationviews.GetLuxuryDestinationProperties.as_view(), name='get_luxury_dest_props')

]
