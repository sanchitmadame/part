from django.urls import path

from apps.master.views import amenity_view
from apps.master.views import location_view
from apps.master.views import utility_category_view
from apps.master.views import faq_view
from apps.master.views import banner_view
from apps.master.views import role_master_view
from apps.master.views import sharepattern
from apps.master.views import specification_view
from apps.master.views import occasion_and_relationship
from apps.master.views import home_banner
from apps.master.views import investor_logo
from apps.master.views import lead_type
from apps.master.views import contact_us
from apps.master.views import office_address

urlpatterns = [
    # country
    path('country/', location_view.CountryView.as_view(), name='CountryView'),
    path('country/<slug:slug>/', location_view.CountryView.as_view(), name='CountryView'),
    path('countryget/', location_view.CountryGetView.as_view()),
    # country state 
    path('country/<slug:slug>/state/', location_view.CountryStateView.as_view(), name='CountryStateView'),
    path('country/<slug:countryslug>/state/<slug:stateslug>/', location_view.CountryStateView.as_view(), name='CountryStateView'),
    path('countryget/<slug:slug>/stateget/', location_view.CountryStateGetView.as_view()),
    # country state city
    path('country/<slug:countryslug>/state/<slug:stateslug>/city/', location_view.StateCityView.as_view(), name='StateCityView'),
    path('country/<slug:countryslug>/state/<slug:stateslug>/city/<slug:cityslug>/', location_view.StateCityView.as_view(), name='StateCityView'),
    path('countryget/<slug:countryslug>/stateget/<slug:stateslug>/cityget/', location_view.StateCityGetView.as_view()),
    # country city
    path('country/<slug:countryslug>/city/', location_view.CountryCityView.as_view(), name='CountryCityView'),
    path('country/<slug:countryslug>/city/<slug:cityslug>/', location_view.CountryCityView.as_view(), name='CountryCityView'),
    path('countryget/<slug:countryslug>/cityget/', location_view.CountryCityGetView.as_view()),

    # Active and Deactive country city state 
    path('countrystatus/<slug:slug>/', location_view.CountryStatusUpdate.as_view(), name='CountryStatusUpdate'),
    path('statestatus/<slug:slug>/', location_view.StateStatusUpdate.as_view(), name='StateStatusUpdate'),
    path('citystatus/<slug:slug>/', location_view.CityStatusUpdate.as_view(), name='CityStatusUpdate'),

    # Amenities
    path('amenities/', amenity_view.AmenitiesView.as_view()),
    path('amenities/<int:id>/', amenity_view.AmenitiesView.as_view()),
    path('amenitiesstatus/<int:id>/', amenity_view.AmenitiesStatusUpdate.as_view()),
    path('amenitiesget/', amenity_view.AmenitiesGetView.as_view()),

    # user side get api

    path('amenitiesuser/', amenity_view.AmenitiesUserSide.as_view()),

    # Specification
    path('specification/', specification_view.SpecificationView.as_view()),
    path('specificationstatusupdate/', specification_view.SpecificationStatusUpdate.as_view()),
    path('specificationget/', specification_view.SpecificationGetView.as_view()),

    #  user side Specification get api
    path('specificationuser/', specification_view.SpecificationsUser.as_view()),

    # FAQCategoryView get 
    path('faqcategory/', faq_view.FAQCategoryView.as_view(), name='faqcategory'),
    path('faqcategory/<int:id>/', faq_view.FAQCategoryView.as_view(), name='faqcategory'),
    #   Sattus category
    path('faqcategorystatus/', faq_view.FAQCategoryStatusView.as_view(), name='faqcategorystatus'),
    # for edit show data
    path('categoryget/', faq_view.FAQCategoryGet.as_view(), name='categoryget'),
    path('faqanswer/', faq_view.FAQAnswerView.as_view(), name='faqanswer'),
    path('faqanswer/<int:id>/', faq_view.FAQAnswerView.as_view(), name='faqanswer'),
    # status change
    path('faqanswerstatus/', faq_view.FAQAnswerStatusView.as_view(), name='faqanswerstatus'),
    # dislapy change
    path('faqanswertagstatus/', faq_view.FAQAnswerTagStatusView.as_view(), name='faqanswertagstatus'),
    path('faqanswerget/', faq_view.FAQAnswerGet.as_view(), name='faqanswerget'),
    path('displayFaq/', faq_view.DisplayFAQAnswer.as_view(), name='displayFaq'),

    path('banner/', banner_view.BannerView.as_view(), name='banner'),
    path('banner/<int:id>/', banner_view.BannerView.as_view(), name='banner'),

    # Utility Category
    path('utilitycategory/', utility_category_view.UtilityCategoryView.as_view(), name='utilitycategory'),
    path('category/', utility_category_view.CategoryView.as_view(), name='category'),
    path('categorytatusupdate/', utility_category_view.CategoryStatusUpdate.as_view(), name='categorytatusupdate'),

    # Role Master Category
    path('rolemastercategory/', role_master_view.RoleMasterCategoryView.as_view(), name='rolemastercategory'),
    path('rolemastercategoryget/', role_master_view.RoleMasterCategoryGetView.as_view(), name='rolemastercategoryget'),
    path('rolemastercategorystatusupdate/', role_master_view.RoleMasterCategoryStatusUpdate.as_view(), name='rolemastercategorystatusupdate'),

    # Role Master
    path('rolemaster/', role_master_view.RoleMasterView.as_view(), name='rolemaster'),
    path('rolemasterget/', role_master_view.RoleMasterGetView.as_view(), name='rolemasterget'),
    path('rolemasterstatusupdate/', role_master_view.RoleMasterStatusUpdate.as_view(), name='rolemasterstatusupdate'),

    # sharepattern
    path('sharepattern/', sharepattern.SharePatternView.as_view(), name='sharepattern'),
    # status update 
    path('updatestatussharepattern/', sharepattern.UpdateStatusSharePattern.as_view(), name='updatestatussharepattern'),

    # Role Master
    path('occasion/', occasion_and_relationship.OccasionView.as_view(),name='occasion'),
    path('relationShip/', occasion_and_relationship.RelationShipView.as_view(),name='relationShip'),

    # home_banner, investor_logo, lead_type , website lead
    path('home-banner/', home_banner.HomeBannerAPIView.as_view(), name='home_banner'),
    path('home-banner/<int:pk>/', home_banner.HomeBannerAPIView.as_view(), name='home_banner'),
    path('home-banner-get/', home_banner.HomeBannerGetAPIView.as_view(), name='home_banner_get'),

    path('investor-logo/', investor_logo.InvestorsLogoAPIView.as_view(), name='investor_logo'),
    path('investor-logo/<int:pk>/', investor_logo.InvestorsLogoAPIView.as_view(), name='investor_logo'),
    path('investor-logo-get/', investor_logo.InvestorsLogoGetAPIView.as_view(), name='investor_logo_get'),

    path('lead-type/', lead_type.LeadTypeAPIView.as_view(), name='lead_type'),
    path('lead-type/<int:pk>/', lead_type.LeadTypeAPIView.as_view(), name='lead_type'),

    path('website-lead/', lead_type.WebsiteLeadAPIView.as_view(), name='website_lead'),
    path('website-lead/<int:pk>/', lead_type.WebsiteLeadAPIView.as_view(), name='lead_type'),

    # contact us que type, Contact us, office address
    path('cont-us-que-type/', contact_us.ContUsQueTypeAPIView.as_view(), name='cont_us_que_type'),
    path('cont-us-que-type/<int:pk>/', contact_us.ContUsQueTypeAPIView.as_view(), name='cont_us_que_type'),
    path('cont-us-que-type-get/', contact_us.ContUsQueTypeGetAPIView.as_view(), name='cont_us_que_type_get'),

    path('contact-us/', contact_us.ContactUsAPIView.as_view(), name='contact_us'),
    path('contact-us/<int:pk>/', contact_us.ContactUsAPIView.as_view(), name='contact_us'),

    path('office-address-master/', office_address.OfficeAddressMasterAPIView.as_view(), name='office_address_master'),
    path('office-address-master/<int:pk>/', office_address.OfficeAddressMasterAPIView.as_view(), name='office_address_master'),
    path('office-address-master-get/', office_address.OfficeAddressMasterGetAPIView.as_view(), name='office_address_master_get'),
    path('office-address-master-status/<int:pk>/', office_address.OfficeAddressMasterStatusAPIView.as_view(), name='office_address_master_status'),

]

