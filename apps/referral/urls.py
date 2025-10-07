from django.urls import path
from rest_framework import routers
from django.conf.urls import include

from apps.referral.views import referral_user_type
from apps.referral.views import referral_coupon_type
from apps.referral.views import refferal_master
from apps.referral.views import campaign
from apps.referral.views import coupon
from apps.referral.views import wallet
from apps.referral.views import assign_coupon
from apps.referral.views import generate_referral
from apps.referral.views import campaign_coupon
from apps.referral.views import referral_status
from apps.referral.views import referral_api_user_side
from apps.referral.views import standard_coupon_assign
from apps.referral.views import products


router = routers.DefaultRouter()

urlpatterns = [

    # Referral Modules *************************************

    path('', include(router.urls)),
    # Referral Master
    path('reffralmaster/', refferal_master.ReffralMasterView.as_view()),
    path('reffralmasterupdate/', refferal_master.ReffralMasterUpdateView.as_view()),
    # campaign Master
    path('campaign/', campaign.CampaignView.as_view()),
    path('campaignupdate/', campaign.CampaignUpdateView.as_view()),
    # Referral user type
    path('reffralusertype/', referral_user_type.ReffralUserTypeView.as_view()),
    path('reffralusertypestatus/', referral_user_type.ReffralUserTypeStatusView.as_view()),
    path('reffralusertypeget/', referral_user_type.ReffralUserTypeGetView.as_view()),
    # Referral coupon type
    path('reffralcoupontype/', referral_coupon_type.ReffralCouponTypeView.as_view()),
    path('reffralcoupontypestatus/', referral_coupon_type.ReffralCouponTypeStatusView.as_view()),
    path('reffralcoupontypeget/', referral_coupon_type.ReffralCouponTypeGetView.as_view()),
    # Coupon -- Standard and Campaign
    path('campaigncoupon/', campaign_coupon.CampaignCouponView.as_view()),
    # path('couponstatus/', CouponSuspendView.as_view()),

    # genereate referral
    path('generatereferral/', generate_referral.GenerateReferralView.as_view()),
    path('referral-code/', generate_referral.ReferralCodeApply.as_view()),
    path('referralusers/', generate_referral.ReferralUsersView.as_view()),
    # referral status
    path('referralstatus/', referral_status.ReferralStatusView.as_view()),
    path('referralstatus/csv/', referral_status.ReferralStatusCSVView.as_view()),

    # Promotions Module *******************************************************************

    # Coupon Master
    path('coupon/', coupon.CouponView.as_view()),
    path('coupon-rental/', coupon.CouponRentalAPIView.as_view()),
    path('couponstatus/', coupon.CouponSuspendView.as_view()),

    # Product
    path('product/', products.ProductsAPIView.as_view()),

    # wallet
    path('wallet/', wallet.WalletView.as_view()),
    path('allwallettransaction/', wallet.WalletTransactionListView.as_view()),

    # standatd coupon assign to user
    path('standardcouponapprove/', standard_coupon_assign.StandardCouponApproveView.as_view()),
    path('standardcoupon/', standard_coupon_assign.StandardCouponView.as_view()),
    path('standardcouponassign/', standard_coupon_assign.StandardCouponAssignView.as_view()),

    # assign coupon
    # only aprrove user show
    path('usergetforcoupon/', assign_coupon.UserGetAPI.as_view()),
    path('couponlist/', assign_coupon.ActiveCouponsListView.as_view()),
    path('assigncoupon/', assign_coupon.AssignCouponAPI.as_view()),

    # get allcampain
    path('allcampain/', campaign.CampaignUserGetApi.as_view()),
    path('referral_user/', campaign.Referral_User.as_view()),
    path('apply_ref/', campaign.Apply_Ref.as_view()),
    path('sendrefferalbyuser/', referral_status.SendRefferalByUser.as_view()),

    # user side
    path('referralbyget/', referral_api_user_side.ReferralByGet.as_view()),
    path('user_reffral_status/', referral_api_user_side.User_reffral_status.as_view()),
    path('allreferraluser/', referral_api_user_side.AllReferralUserView.as_view()),

]
