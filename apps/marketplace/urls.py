from django.urls import path

from apps.marketplace.views import views
from apps.marketplace.views import booking_history_view
from apps.marketplace.views import sell_share_view
from apps.marketplace.views import share_transfer_view

urlpatterns = [
    path('resalepropertystatus/', views.ResalePropertyStatusView.as_view(), name='resalepropertystatus'),

    path('bookinghistory/', booking_history_view.BookingHistoryView.as_view(), name='bookinghistory'),
    # sell share 1st page
    path('userpropertyshare/', views.UserPropertyShare.as_view(), name='userpropertyshare'),
    # sale share 2nd form and All Resale Property request Admin Side
    path('resaleproperty/', views.ResalePropertyView.as_view(), name='resaleproperty'),
    # admin side resell request approve reject
    path('resaleadminaction/', views.ResaleAdminActionView.as_view(), name='resaleadminaction'),
    # Resale Control  
    path('resalerequeststatus/', views.ResaleRequestStatusView.as_view(), name='resalerequeststatus'),
    # submit price
    path('resaleuseraction/', views.ResaleUserActionView.as_view(), name='resaleuseraction'),
    # send mail to Co Owners
    path('sendmailstocoowners/', views.SendMailsToCoOwners.as_view()),

    path('interest/<str:token>/', views.InterestedUserView.as_view()),
    path('propertyresalepurchaselead/', views.PropertyResalePurchaseLeadView.as_view()),

    path('sharetranferstatusupdate/', sell_share_view.ShareTranferStatusUpdateView.as_view(),
         name='sharetranferstatusupdate'),
    # Share transfer
    path('validateinvoices/', share_transfer_view.ValidateInvoicesView.as_view()),
    path('sharetransferpurchaselead/', share_transfer_view.ShareTransferPurchaseLeadView.as_view()),
    path('resendotpforsharetranfer/', share_transfer_view.ReSendOTPForShareTranferView.as_view()),
    path('sharetranferview/', share_transfer_view.ShareTranferView.as_view()),
    path('activecoowners/', share_transfer_view.ActiveCoownersView.as_view()),
    path('allregisterusers/', share_transfer_view.AllRegisterUsersView.as_view()),
    path('resaleregisteruser/', views.ResaleRegisterUserView.as_view()),

]
