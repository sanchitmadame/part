from django.urls import path

from apps.common_api.views import country
from apps.common_api.views import banner_get
from apps.common_api.views import FAQCategory
from apps.common_api.views import allpropertyget
from apps.common_api.views import user_property_view

urlpatterns = [
    # home page api to show user
    path('getbanner/', banner_get.BannerGetAPI.as_view()),
    path('searchproperty/', allpropertyget.SearchAPI.as_view()),
    path('all_property_get/', allpropertyget.AllPropertyGetAPI.as_view()),
    # get api for user to show all FAQ
    path('faqcategoryall/', FAQCategory.FAQCategoryGetAPI.as_view()),
    path('faqanswerall/', FAQCategory.FAQAnswerGetAPI.as_view()),
    path('faqcategoryfaqans/', FAQCategory.FAQCategoryFAQAnsAPI.as_view()),

    path('countrygetview/', country.CountryGetView.as_view()),
    path('countrygetview/<slug:slug>/stategetview/', country.StateViewAllGetAPI.as_view()),
    path('countrygetview/<slug:countryslug>/stategetview/<slug:stateslug>/cityget/', country.CityGetAPI.as_view()),
    path('countrygetview/<slug:countryslug>/cityget/', country.CountryCityGetAPI.as_view()),

    # User Approved property serializer
    path('getalluserapprovedproperty/', user_property_view.GetAllUserApprovedPropertyView.as_view(), name='getalluserapprovedproperty'),
    path('userbooking/', user_property_view.UserBookingView.as_view()),
    path('userbookingyearstatus/', user_property_view.UserBookingYearStatusView.as_view()),
    path('Propertytypeall/', allpropertyget.PropertyTypeGetapiView.as_view()),
    path('upcominguserbooking/', user_property_view.UpcomingUserBookingView.as_view()),

    path('propertyalldetails/', allpropertyget.PropertyAllDetailsView.as_view()),
    path('homeproperty/', allpropertyget.FourePropertyAPI.as_view()),
    # Acive property
    path('allactiveproperty/', allpropertyget.AllActivePropertyGetApi.as_view()),
    path('similarproperties/', allpropertyget.SimilarPropertiesView.as_view()),
    #  Sold Property
    path('allsoldproperty/', allpropertyget.AllSoldPropertyGetApi.as_view()),
    path('allresaleproperty/', allpropertyget.AllResalePropertyGetApi.as_view()),
    path('propertypurchaseleadsdetails/', allpropertyget.PropertyPurchaseLeadsDetailsView.as_view()),

]
