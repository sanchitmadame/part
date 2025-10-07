from django.urls import path

from apps.users.views import (
    family_member,
    forgetpassword,
    forgotpassword_admin,
    login,
    registered_user,
    share_holders,
    user_auth,
    user_occasion,
)

urlpatterns = [
    path("accounttype/", user_auth.AccountTypeView.as_view(), name="accounttypeView"),
    path(
        "accounttype/<int:id>/",
        user_auth.AccountTypeView.as_view(),
        name="accounttypeView",
    ),
    path("signup/", user_auth.SignUpView.as_view(), name="signup"),
    path(
        "SocialMedia_Login_Signup_Api/",
        login.SocialMediaLoginSignupAPI.as_view(),
        name="SocialMedia_Login_Signup_Api",
    ),
    # admin side login and forget password and reset password
    path("login/", login.AuthLoginView.as_view(), name="login"),
    path("verifyemail/", user_auth.VerifyEmail.as_view(), name="verifyemail"),
    path("sendmailapi/", user_auth.SendMailApi.as_view(), name="sendmailapi"),
    path("fogetpasswordapi/", forgotpassword_admin.ForgetPasswordAPIView.as_view()),
    path("passwordresetapi/", forgotpassword_admin.PasswordResetApiView.as_view()),
    path("verifyotpadmin/", forgotpassword_admin.VerifyOTPAdminView.as_view()),
    # famaily member login and set password
    path(
        "familymembersetpassword/", family_member.FamilyMemberSetPasswordAPi.as_view()
    ),
    path("updateprofile/", user_auth.UpdateProfileView.as_view(), name="updateprofile"),
    # update email to user
    path("emailupdate/", user_auth.UpdateEmailView.as_view(), name="emailupdate"),
    # in profile APi for user profile
    path(
        "passwordandsecurity/",
        user_auth.PasswordAndSecurityView.as_view(),
        name="passwordandsecurity",
    ),
    path(
        "twofactorauth/",
        user_auth.TwoFactorAuthentication.as_view(),
        name="twofactorauth",
    ),
    path("forgotpassword/", user_auth.ForgotPassword.as_view(), name="forgotpassword"),
    # path('socialmedialoginsignup/',SocialMediaLoginSignupApi.as_view(),name='socialmedialoginsignup'),
    path('registeruser/', registered_user.RegisterUserView.as_view(), name='registeruser'),
    path('registeruser/csv/', registered_user.RegisterUserCSVView.as_view(), name='registeruser'),
    path('registeruserallview/',registered_user.RegisterUserAllView.as_view(),name='registeruserallview'),
    path('alluserdetails/', registered_user.AllUserDetailsView.as_view(), name='alluserdetails'),
    path('sync-hupspot-cont/<int:user_id>/', registered_user.HubspotSyncApiView.as_view(), name='sync_hupspot_cont'),
    path('sharehoders/', share_holders.ShareHoldersView.as_view()),

    path('signupsuperuser/', user_auth.SignUpSuperUser.as_view(), name='signupsuperuser'),
    path('userlogin/', login.AuthUserLoginView.as_view(), name='userlogin'),
    # whithout barrier tokens
    path("otp_verification/", login.OTPVerificationView.as_view(), name="userlogin"),
    # User side Forget password
    path('reset_password/', forgetpassword.FogetPasswordAPi.as_view(), name='reset_password'),
    path('code-expire/', forgetpassword.CodeExpireAPIView.as_view(), name='code_expire'),
    path('set_password/', forgetpassword.SetPasswordAPi.as_view(), name='set_password'),
    path('verify_otp/', forgetpassword.VerifyOTPView.as_view(), name='verifyotp'),
    path('resendverifyemail/', forgetpassword.ResendVerifyEmail.as_view(), name='ResendVerifyEmail'),
    # email update
    path(
        "UpdateEmailView/", user_auth.UpdateEmailView.as_view(), name="UpdateEmailView"
    ),
    path(
        "emailupdateview/", user_auth.EmailupdateView.as_view(), name="emailupdateview"
    ),
    # get for user id show all data
    path("userdetail/", user_auth.UserDetailView.as_view(), name="userdetail"),
    path(
        "auth/login/google/", login.GoogleLoginApi.as_view(), name="login-with-google"
    ),
    path("useroccasion/", user_occasion.UserOccasionView.as_view(), name="occasion"),
    path(
        "user-acc-del-req/<str:action>/",
        registered_user.UserAccountDeletionAPIView.as_view(),
        name="user_acc_del_req",
    ),
    path(
        "user-acc-react-req/<str:action>/",
        registered_user.UserAccountReactivateAPIView.as_view(),
        name="user_acc_react_req",
    ),
    path(
        "user/account/delete/scheduler/request/",
        registered_user.DeleteRequestedAccounts.as_view(),
    ),
    path(
        "user/account/delete/requests/",
        registered_user.GetDeleteRequestedAccountsAPIView.as_view(),
    ),
    path(
        "permanent/user/deleted/records/",
        registered_user.PermanentUserDeletionAPIView.as_view(),
    ),
    # path('test/user/account/delete/requests/', registered_user.TestDeleteRequestCreationAPIView.as_view()),
]
