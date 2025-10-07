from django.urls import path

from apps.investor.views import masters as master_views
from apps.investor.views import transactions as transactions_views
from apps.investor.views import supporting as supporting_views
from apps.investor.views import dashboard as dashboard_views
from apps.investor.views import portfolio as portfolio_views
from apps.investor.views import user_wallet as user_wallet_views
from apps.investor.views import referral as referral_views


urlpatterns = [
    # Masters
    path('investors/master/share-price/', master_views.SharePriceMasterAPIView.as_view(), name='share_price_master'),
    path('investors/master/share-price/csv/', master_views.SharePriceMasterCSVAPIView.as_view(), name='share_price_master_csv'),
    path('investors/master/share-price/<int:pk>/', master_views.SharePriceMasterDetailAPIView.as_view(), name='share_price_master'),
    path('investors/master/offer-price/', master_views.OfferPriceMasterAPIView.as_view(), name='offer_price_master'),
    path('investors/master/offer-price/csv/', master_views.OfferPriceMasterCSVAPIView.as_view(), name='offer_price_master_csv'),
    path('investors/master/offer-price/<int:pk>/', master_views.OfferPriceMasterDetailAPIView.as_view(), name='offer_price_master'),
    path('investors/master/purchase-limit/', master_views.SharePurchaseLimitMasterAPIView.as_view(), name='share_purchase_limit_master'),
    path('investors/master/purchase-limit/csv/', master_views.SharePurchaseLimitMasterCSVAPIView.as_view(), name='share_purchase_limit_master_csv'),
    path('investors/master/purchase-limit/<int:pk>/', master_views.SharePurchaseLimitMasterDetailAPIView.as_view(), name='share_purchase_limit_master'),
    path('investors/master/knowledge/', master_views.KnowledgeMasterAPIView.as_view(), name='knowledge_master'),
    path('investors/master/knowledge/csv/', master_views.KnowledgeMasterCSVAPIView.as_view(), name='knowledge_master_csv'),
    path('investors/master/knowledge/<int:pk>/', master_views.KnowledgeMasterDetailAPIView.as_view(), name='knowledge_master'),
    path('investors/master/onboarding-step/', master_views.OnboardingStepMasterAPIView.as_view(), name='onboarding_step_master'),
    path('investors/master/onboarding-step/csv/', master_views.OnboardingStepMasterCSVAPIView.as_view(), name='onboarding_step_master_csv'),
    path('investors/master/onboarding-step/<int:pk>/', master_views.OnboardingStepMasterDetailAPIView.as_view(), name='onboarding_step_master'),
    path('investors/master/wallet/', master_views.WalletAPIView.as_view(), name='wallet_master'),
    path('investors/master/wallet/csv/', master_views.WalletCSVAPIView.as_view(), name='wallet_master_csv'),
    path('investors/master/wallet/<int:pk>/', master_views.WalletDetailAPIView.as_view(), name='wallet_master'),

    path('investors/admin/investor/<int:user_id>/profile-status/', master_views.ProfileStatusAPIView.as_view(), name='profile_status'),
    path('investors/admin/investor/<int:user_id>/profile-status/<int:pk>/', master_views.ProfileStatusDetailAPIView.as_view(), name='profile_status'),
    path('investors/admin/user-orders/', master_views.UserOrderAPIView.as_view(), name='user_order'),
    path('investors/admin/user-orders/csv/', master_views.UserOrderCSVAPIView.as_view(), name='user_order'),

    # transactions
    path('investors/admin/investor/<int:user_id>/share-purchase/<int:property_id>/', transactions_views.SharePurchaseAPIView.as_view(), name='share_purchase'),
    path('investors/admin/investor/<int:user_id>/wallet-recharge/', transactions_views.WalletRechargeAPIView.as_view(), name='wallet_recharge'),
    path('investors/admin/investor/transactions-history/', transactions_views.TransactionsHistoryAPIView.as_view(), name='transactions_history'),
    path('investors/admin/investor/transactions-history/csv/', transactions_views.TransactionsHistoryCSVAPIView.as_view(), name='transactions_history_csv'),

    # Supporting
    path('investors/admin/currency-list/', supporting_views.CurrencyListAPIView.as_view(), name='currency_list'),
    path('investors/admin/users-list/', supporting_views.UsersListAPIView.as_view(), name='users_list'),
    path('investors/admin/properties-list/', supporting_views.PropertiesListAPIView.as_view(), name='properties_list'),
    path('investors/admin/investor/profile-statuses/', supporting_views.AllProfileStatusesAPIView.as_view(), name='all_profile_statuses'),
    path('investors/admin/investor/profile-statuses/csv/', supporting_views.AllProfileStatusesCSVAPIView.as_view(), name='all_profile_statuses'),
    path('investors/admin/property/<str:property_id>/share-price-n-limit/', supporting_views.PropertySharePriceAndPurchaseLimitAPIView.as_view(), name='share_price_n_limit'),

    # Dashboard
    path('investors/dashboard/<int:user_id>/onboarding-status/', dashboard_views.OnboardingStatusAPIView.as_view(), name='dashboard_onboarding_status'),
    path('investors/dashboard/<int:user_id>/total-investments/', dashboard_views.TotalInvestmentsAPIView.as_view(), name='dashboard_total_investments'),
    path('investors/dashboard/<int:user_id>/portfolio/', dashboard_views.PortfolioAPIView.as_view(), name='dashboard_portfolio'),
    path('investors/dashboard/knowledge/', dashboard_views.KnowledgeAPIView.as_view(), name='dashboard_knowledge'),
    path('investors/dashboard/<int:user_id>/transaction-history/', dashboard_views.TransactionHistoryAPIView.as_view(), name='dashboard_transaction_history'),

    # Portfolio
    path('investors/portfolio/<int:user_id>/', portfolio_views.InvestorPortfolioAPIView.as_view(), name='portfolio_investor_portfolio'),
    path('investors/wallet/overview/<int:user_id>/', user_wallet_views.UserWalletDashboardAPIView.as_view(), name='user_wallet_overview'),

    # Referral
    path('investors/referral/overview/<int:user_id>/', referral_views.UserReferralOverviewAPIView.as_view(), name='user_referral_overview'),

]
