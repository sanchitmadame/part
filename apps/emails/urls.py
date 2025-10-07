from django.urls import path

from apps.emails import views

urlpatterns = [
    path('countries_list/', views.countries_list, name='countries_list'),
    path('states_list/', views.states_list, name='states_list'),
    path('cities_list/', views.cities_list, name='cities_list'),
    path('amenities_list/', views.amenities_list, name='amenities_list'),
    path('faq_categories/', views.faq_categories, name='faq_categories'),
    path('faq_answers/', views.faq_answers, name='faq_answers'),
    path('banners_list/', views.banners_list, name='banners_list'),
    path('utility_category_list/', views.utility_category_list, name='utility_category_list'),
    path('property_type_list/', views.property_type_list, name='property_type_list'),
    path('properties_list/', views.properties_list, name='properties_list'),
    path('property_amenities_list/', views.property_amenities_list, name='property_amenities_list'),
    path('reffral_master/', views.reffral_master, name='reffral_master'),
    path('reffral_user_type/', views.reffral_user_type, name='reffral_user_type'),
    path('reffral_coupon_type/', views.reffral_coupon_type, name='reffral_coupon_type'),
    path('campaign_api/', views.campaign_api, name='campaign_api'),
    path('coupon_list/', views.coupon_list, name='coupon_list'),
]
