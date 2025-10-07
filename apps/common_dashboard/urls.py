from django.urls import path

from apps.common_dashboard.views import dashboard as dashboard_views
from apps.common_dashboard.views import my_rewards as my_rewards_views
from apps.common_dashboard.views import offers as offers_views
from apps.common_dashboard.views import refer_and_earn as referral_views


urlpatterns = [
# Dashboard
    path('common_dashboard/dashboard/username/', dashboard_views.WelComeUserNameAPIView.as_view(), name='dashboard_username'),
    path('common_dashboard/dashboard/profile-complete-status/', dashboard_views.ProfileCompletePercentageAPIView.as_view(), name='dashboard_profile_complete_status'),
    # path('common_dashboard/dashboard/profile/', dashboard_views.PersonalDetailsAPIView.as_view(), name='dashboard_profile'),
    path('common_dashboard/dashboard/language/', dashboard_views.LanguageAPIView.as_view(), name='dashboard_language'),
    path('common_dashboard/dashboard/currency/', dashboard_views.CurrencyAPIView.as_view(), name='dashboard_currency'),
    path('common_dashboard/dashboard/timezone/', dashboard_views.TimeZoneAPIView.as_view(), name='dashboard_timezone'),
    path('common_dashboard/dashboard/preferences/', dashboard_views.PreferenceAPIView.as_view(), name='dashboard_preference'),
    path('common_dashboard/dashboard/notification/', dashboard_views.NotificationsAPIView.as_view(), name='dashboard_notification'),
    path('common_dashboard/dashboard/notification-count/', dashboard_views.NotificationCountAPIView.as_view(), name='dashboard_notification_count'),
# My Rewards
    path('common_dashboard/my-rewards/total-rewards/', my_rewards_views.TotalRewardsAPIView.as_view(), name='my_rewards_total_rewards'),
    path('common_dashboard/my-rewards/available-withdrawal/', my_rewards_views.PendingRewardsAPIView.as_view(), name='my_rewards_pending_rewards'),
    path('common_dashboard/my-rewards/pending-rewards/', my_rewards_views.AvailableWithdrawalAPIView.as_view(), name='my_rewards_available_withdrawal'),
    path('common_dashboard/my-rewards/rewards-history/', my_rewards_views.RewardsHistoryAPIView.as_view(), name='my_rewards_history'),
    # path('common_dashboard/my_rewards/premium-membership/', my_rewards_views..as_view(), name='my_rewards'),
# Offers
    path('common_dashboard/offer/all-offers/', offers_views.AllOffersAPIView.as_view(), name='offers_all'),
    path('common_dashboard/offer/co-owner-offers/', offers_views.CoOwnersOffersAPIView.as_view(), name='offers_co_owners_offers'),
    path('common_dashboard/offer/investor-offers/', offers_views.InvestorOffersAPIView.as_view(), name='offers_investor_offers'),
    path('common_dashboard/offer/landlord-offers/', offers_views.LandlordOffersAPIView.as_view(), name='offers_landlord_offers'),
    path('common_dashboard/offer/coupon-offer-details/', offers_views.CouponOffersDetailsAPIView.as_view(), name='offers_coupon_details'),

# Refer and Earn
    path('common_dashboard/refer-and-earn/referral-code/<str:user_id>/', referral_views.ReferralCodeAPIView.as_view(), name='referral_code'),
    path('common_dashboard/refer-and-earn/total-cash-earn/<str:user_id>/', referral_views.TotalCashAPIView.as_view(), name='referral_total_cash'),
    path('common_dashboard/refer-and-earn/pending-cash/<str:user_id>/', referral_views.PendingCashAPIView.as_view(), name='referral_pending_cash'),
    path('common_dashboard/refer-and-earn/customer/<str:user_id>/', referral_views.SignUpAndCustomerAPIView.as_view(), name='referral_customer'),
    path('common_dashboard/refer-and-earn/referral-history/<str:user_id>/', referral_views.ReferralHistoryAPIView.as_view(), name='referral_referral_history'),
    path('common_dashboard/refer-and-earn/terms-and-condition/<str:user_id>/', referral_views.TermsAndConditionsAPIView.as_view(), name='referral_terms_and_condition'),

# setting

# profile
]