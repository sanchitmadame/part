from django.urls import path

from apps.properties.views import pricing_view
from apps.properties.views import property_view
from apps.properties.views import ribbon_view
from apps.properties.views import holidayrule_view
from apps.properties.views import purchase_request
from apps.properties.views import property_amenity
from apps.properties.views import property_type
from apps.properties.views import property_share
from apps.properties.views import property_specification
from apps.properties.views import property_quota_view
from apps.properties.views import property_maintenance
from apps.properties.views import property_pricing_quarter_view
from apps.properties.views import property_manager_view
from apps.properties.views import property_wishlist_view
from apps.properties.views import bidnow_view
from apps.properties.views import add_userquota_and_star_night

urlpatterns = [
    # Property Pricing
    path('propertyprice/', pricing_view.PropertyPricingView.as_view(), name='PropertyPricingView'),
    path('propertyprice/<int:id>/', pricing_view.PropertyPricingView.as_view(), name='PropertyPricingView'),
    path('propertypricingstatus/<int:id>/', pricing_view.PropertyPricingStatusUpdate.as_view(), name='PropertyPricingStatusUpdate'),
    path('propertypricingquarter/', property_pricing_quarter_view.PropertyPricingQuarterView.as_view()),
    # get api behalf of property_id
    path('propertypricingquarterall/', property_pricing_quarter_view.PropertyQuoterlySharePricingAllView.as_view()),
    path('averageofpropertyquoterlysharepricing/', property_pricing_quarter_view.AverageOfPropertyQuoterlySharePricingView.as_view()),

    # Property share
    path('propertyshare/', property_share.PropertyShareView.as_view(), name='propertyshare'),
    path('searchpropertyshare/', property_view.SearchPropertyShareView.as_view(), name='searchpropertyshare'),
    # Property type
    path('propertytype/', property_type.PropertyTypeView.as_view(), name='PropertyTypeView'),
    path('propertytype/<int:id>/', property_type.PropertyTypeView.as_view(), name='PropertyTypeView'),
    path('propertytypestatus/<int:id>/', property_type.PropertyTypeStatusUpdate.as_view(), name='PropertyTypeStatusUpdate'),
    path('propertytypeget/', property_type.PropertyTypeGetView.as_view(), name='propertytypeget'),
    # property 
    path('property/', property_view.PropertyView.as_view(), name='PropertyView'),
    path('propertystatus/', property_view.PropertyStatusUpdate.as_view(), name='PropertyStatusUpdate'),
    path('allproperty/', property_view.AllPropertyView.as_view(), name='AllPropertyView'),
    path('propertyimages/', property_view.GetAllPropertyImagesView.as_view(), name='AllPropertyImagesView'),
    path('propertydetails/', property_view.PropertyDetailsView.as_view(), name='PropertyDetailsView'),
    path('propertyget/', property_view.PropertyGetView.as_view(), name='PropertyGetView'),
    path('propertyhomepagelisting/', property_view.PropertyHomePageListingView.as_view(), name='PropertyHomePageListingView'),

    path('propertyotherimage/', property_view.PropertyOtherImageView.as_view(), name='PropertyOtherImageView'),
    path('propertyfloorimage/', property_view.PropertyFloorImageView.as_view(), name='PropertyFloorImageView'),
    # Property Amenity
    path('propertyamenity/', property_amenity.PropertyAmenityView.as_view(), name='PropertyAmenityView'),
    path('propertyamenitystatus/<int:id>/', property_amenity.PropertyAmenityUpdate.as_view(), name='PropertyAmenityUpdate'),
    path('propertyamenityget/', property_amenity.GetAllPropertyAmenity.as_view(), name='GetAllPropertyAmenity'),
    # Property Status Update
    path('propertyarchive/', property_view.PropertyArchiveView.as_view(), name='propertyarchive'),
    path('propertybookingstatus/', property_view.PropertyBookingStatusView.as_view(), name='propertybookingstatus'),
    path('propertyisstatus/', property_view.PropertyIsStatusView.as_view(), name='propertyisstatus'),
    path('propertyshowpricestatus/', property_view.PropertyShowPriceStatusView.as_view(), name='propertyshowpricestatus'),
    # Property ribbon 
    path('propertyribbons/', ribbon_view.PropertyRibbonsView.as_view(), name='propertyribbons'),
    # property holiday
    path('propertyholiday/', holidayrule_view.PropertyHolidayView.as_view(), name='propertyholiday'),

    # Property Purchase request
    path('propertypurchaseleads/', purchase_request.PropertyPurchaseLeadsView.as_view(), name='propertypurchaseleads'),
    path('propertypurchaseleadsupadte/', purchase_request.PropertyPurchaseLeadsUpdateView.as_view()),
    path('propertyagreementfile/', purchase_request.PropertyAgreementFileView.as_view()),

    path('bookingrulesview/', purchase_request.BookingRulesView.as_view(), name='propertypurchaseleads'),
    path('getsecrates/', ribbon_view.getsecrates.as_view(), name='getsecrates'),
    # duplicate property
    path('duplicateproperty/', property_view.DuplicatePropertyView.as_view(), name='duplicateproperty'),
    # Property Specification
    path('propertyspecification/', property_specification.PropertySpecificationView.as_view(), name='propertyspecification'),

    # View Property Quota
    path('viewpropertyquota/', property_quota_view.ViewPropertyQuotaView.as_view()),
    # property maintenance days
    path('propertymaintenancedays/', property_maintenance.PropertyMaintenanceDaysView.as_view()),
    # property maneger
    path('propertymanager/', property_manager_view.PropertyManagerView.as_view()),
    path('propertiesforcountry/', property_view.CountryPropertiesView.as_view(), name='propertiesforcountry'),
    path('adminproperty/', property_view.AdminProperty.as_view(), name='adminproperty'),
    path('whishlistview/', property_wishlist_view.WishlistView.as_view(), name='whishlistview'),
    path('userwishlistview/', property_wishlist_view.UserWishlistView.as_view(), name='userwishlistview'),
    path('propertyrealimage/', property_view.PropertyRealImageView.as_view(), name='propertyrealimage'),
    path('getpropertyrealimage/', property_view.GetPropertyRealImageView.as_view(), name='getpropertyrealimage'),
    path('deletepropertyrealimage/', property_view.DeletePropertyRealImageView.as_view(), name='deletepropertyrealimage'),
    # Bid now
    path('bidnow/', bidnow_view.BidnowView.as_view()),
    # User Quota and star night add
    path('userquotaandstarnight/', add_userquota_and_star_night.UserQuotaAndStarNightView.as_view()),
    path('getallpropertyforuserquota/', add_userquota_and_star_night.GetAllPropertyForUserQuotaView.as_view()),
    path('addstarnights/', add_userquota_and_star_night.AddStarNightsView.as_view()),
    path('propertyall/', property_view.PropertyAllView.as_view()),

]