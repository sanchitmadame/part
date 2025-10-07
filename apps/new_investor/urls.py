from django.urls import path

from apps.new_investor.views import masters as master_views
from apps.new_investor.views import dashboard as dashboard_views
from apps.new_investor.views import property as property_views
from apps.new_investor.views import collection as collection_views
from apps.new_investor.views import portfolio as portfolio_views
# from apps.investor.views import user_wallet as user_wallet_views
# from apps.investor.views import referral as referral_views


urlpatterns = [
    path('new-investors/master/setup-investment-account/', master_views.InvestmentAccountSetUp.as_view(), name='setup_investment_account'),
    path('new-investors/master/kyc-verification/', master_views.KYCVerification.as_view(), name='kyc_verifications'),
    path('new-investors/master/bank-details/', master_views.AddBankAccount.as_view(), name='add_bank_account'),
    path('new-investors/master/card-details/', master_views.AddCardDetails.as_view(), name='add_card_details'),

    #"below urls of dashboard related"
    path('new-investors/dashboard/dashboard-portfolio-value/<int:user_id>/', dashboard_views.PortfolioAPIView.as_view(), name='portfolio_value'),
    path('new-investors/dashboard/experiance-slider/<int:user_id>/', dashboard_views.ExperianceSliderAPIView.as_view(), name='experiance_slider'),
    path('new-investors/dashboard/client-testimonial/<int:user_id>/', dashboard_views.TestimonialAPIView.as_view(), name='client_testimonial'),
    path('new-investors/dashboard/portfolio-performance/<int:user_id>/', dashboard_views.PortfolioPerformanceAPIView.as_view(), name='portfolio_performance'),
    path('new-investors/dashboard/latest-transactions/<int:user_id>/', dashboard_views.LatestTransactionAPIView.as_view(), name='latest_transactions'),
    
    #"Property Page related urls"
    path('new-investors/property/property-category/', property_views.PropertyCategoryAPIView.as_view(), name='property_category'),
    path('new-investors/property/property-type/', property_views.PropertyTypeAPIView.as_view(), name='property_type'),
    path('new-investors/property/price-ratio/', property_views.PriceRatioAPIView.as_view(), name='price_ratio'),
    path('new-investors/property/propery-list/<int:user_id>/', property_views.PropertyListAPIView.as_view(), name='property_list'),

    #"Collection Page related urls"
    path('new-investors/collection/save-collection/', collection_views.SaveCollectionAPIView.as_view(), name='save_collection'),
    path('new-investors/collection/my-collection/<int:user_id>/', collection_views.MyCollectionAPIView.as_view(), name='my_collection'),
    path('new-investors/collection/remove-collection/', collection_views.RemoveCollectionAPIView.as_view(), name='remove_collection'),
    
    #"Portfolio page related urls"
    path('new-investors/portfolio/portfolio-calculated_value/<int:user_id>/', portfolio_views.CalculatedValueAPIView.as_view(), name='portfolio_calculated_value'),
    path('new-investors/portfolio/portfolio-health/<int:user_id>/', portfolio_views.PortfolioHealthAPIView.as_view(), name='portfolio_health'),
    path('new-investors/portfolio/assets-type-allocation/<int:user_id>/', portfolio_views.AssetsTypeAllocationsAPIView.as_view(), name='assets_type_allocations'),
    path('new-investors/portfolio/geographic-distribution/<int:user_id>/', portfolio_views.GeographicDistributionAPIView.as_view(), name='geographic_distribution'),

]