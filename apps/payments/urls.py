from django.urls import path

from apps.payments.views import payment_view
from apps.payments.views import subsbase_view
from apps.payments.views import sync
from apps.payments.views import paymob

urlpatterns = [
    path('createpaymentgatewayCustomer/', payment_view.CreatePaymentGatewayCustomer.as_view(), name='createpaymentgatewayCustomer'),  # done
    path('paymentgatewayallcustomer/', payment_view.PaymentGatewayCustomerAPIView.as_view(), name='paymentgatewayallcustomer'),  # done
    path('getuserdetailbasedonpropertyid/', payment_view.GetUserDetailBasedOnPropertyId.as_view(), name='getuserdetailbasedonpropertyid'),
    path('getuserandcustomeruserlist/', payment_view.GetUserAndCustomerUserList.as_view(), name='getuserandcustomeruserlist'),  # done
    path('allocatesubscriptiontouser/', payment_view.AllocateSubscriptionToUser.as_view(), name='allocatesubscriptiontouser'),  # done

    path('paymentgatewaycustomertoken/', payment_view.PaymentGatewayCustomerTokenAPIView.as_view(), name='paymentgatewaycustomertoken'),  # done

    path('getallpaymentgatewayCustomer/', payment_view.GetAllPaymentGatewayCustomer.as_view(), name='getallpaymentgatewayCustomer'),  # done

    # Adhoc Invoice
    path('createdraftinvoice/', payment_view.CreateDraftInvoice.as_view(), name='createdraftinvoice'),
    path('validatedraftinvoice/', payment_view.ValidateDraftInvoice.as_view(), name='validatedraftinvoice'),

    # Get Data Direct From Payment gateway with pagination
    path('getalldraftinvoice/', payment_view.GetAllDraftInvoice.as_view(), name='getalldraftinvoice'),
    path('getallvalidatedinvoice/', payment_view.GetAllValidatedInvoice.as_view(), name='getallvalidatedinvoice'),

    # Get Data from partment Database(validate False invoice)
    path('getalladdhocinvoice/', payment_view.GetAllAddhocInvoice.as_view(), name='getalladdhocinvoice'),
    # Get All Validetd Invoice
    path('getallvalidatedinvoicetrue/', payment_view.GetAllValidatedInvoiceTrue.as_view(), name='getallvalidatedinvoicetrue'),

    # Update Data to Payment gateway as well as in PartmentDB
    path('updateadhocinvoice/', payment_view.UpdateAdhocInvoice.as_view(), name='updateadhocinvoice'),
    # Delete Data to Payment gateway as well as in PartmentDB
    path('deletedraftinvoice/', payment_view.DeleteDraftInvoice.as_view(), name='deletedraftinvoice'),
    # Get all LineItems And ExtraCharges using AddhocInvoice Id   
    path('alllineitemsandextrachanges/', payment_view.AllLineItemsAndExtraChanges.as_view(), name='alllineitemsandextrachanges'),

    path('sendpaymentlink/', payment_view.SendPaymentlink.as_view(), name='sendpaymentlink'),

    path('sendpdflink/', payment_view.SendPdfLink.as_view(), name='sendpdflink'),
    path('getinvoicebasedonproperty/', payment_view.GetInvoiceBasedOnProperty.as_view(), name='getinvoicebasedonproperty'),
    path('getinvoicebasedonuser/', payment_view.GetInvoiceBasedOnUser.as_view(), name='getinvoicebasedonuser'),

    # get  all coupons from Payment gateway
    path('getcouponsfrompaymentgateway/', payment_view.GetCouponsFromPaymentGateway.as_view(), name='getcouponsfrompaymentgateway'),
    # delete coupons from Payment gateway
    path('deletecoupons/', payment_view.DeleteCoupons.as_view(), name='deletecoupons'),

    path('getcreaditdebitamount/', payment_view.GetCreaditDebitAmount.as_view(), name='getcreaditdebitamount'),

    # Subscroiption Plan
    path('getallpaymentgatewaysubscription/', payment_view.GetAllPaymentGatewaySubscription.as_view(), name='getallpaymentgatewaysubscription'),

    # get user having actived subscription plans
    path('allsubscriptionsplans/', payment_view.AllSubscriptionsPlans.as_view(), name='allsubscriptionsplans'),

    # Pause Subscription Plans
    path('pausesubscriptionplan/', payment_view.PauseSubscriptionPlan.as_view(), name='pausesubscriptionplan'),

    # Resume Subscription Plans
    path('resumesubscriptionplan/', payment_view.ResumeSubscriptionPlan.as_view(), name='resumesubscriptionplan'),

    # Immediately Cancle Subscription Plans
    path('immediatelycanclesubscriptionplan/', payment_view.ImmediatelyCancelSubscriptionPlan.as_view(), name='immediatelycanclesubscriptionplan'),

    # End of Billing Cycles Cancle Subscription Plans
    path('endofbillingcyclescancelsubscriptionplans/', payment_view.EndofBillingCyclesCancelSubscriptionPlans.as_view(), name='endofbillingcyclescancelsubscriptionplans'),
    path('getalocatedsubscriptionplan/<int:id>/', payment_view.GetAlocatedSubscriptionPlan.as_view(), name='GetAlocatedSubscriptionPlan'),

    # get all cards
    path('getallcards/', payment_view.GetAllCards.as_view(), name='getallcards'),

    path('webhooks/', payment_view.webhooks.as_view(), name='webhooks'),
    path('subscriptionwebhook/', payment_view.SubscriptionWebhook.as_view(), name='subscriptionwebhook'),

    path('reqestfornewpaymentmethod/', payment_view.ReqestFornewPaymentMethod.as_view(), name='reqestfornewpaymentmethod'),

    path('getallinvoicebyuserid/', payment_view.GetAllInvoiceByUserId.as_view(), name='getallinvoicebyuserid'),

    # get User without paid status
    path('getalladdocinvoicewithoutpaidstatus/', payment_view.GetAllAddocInvoiceWithoutPaidStatus.as_view(), name='getalladdocinvoicewithoutpaidstatus'),

    # get earliest subscription plan
    path('getearliestsubscriptionsplanbasednnuser/', payment_view.GetEarliestSubscriptionsPlanBasedOnUser.as_view(), name='getearliestsubscriptionsplanbasedonuser'),

    # get Over Due User
    path('getoverdueuserofaddocinvoice/', payment_view.GetOverDueUserOfAddocInvoice.as_view(), name='getoverdueuserofaddocinvoice'),

    path('getaddhocinvoicebyid/<int:id>/', payment_view.GetAddhocInvoiceById.as_view(), name='getaddhocinvoicebyid'),

    # Dashboard APIs
    # total amount of ad-hoc and subscription plan
    path('gettotalofaddhocandsubscriptionplaninvoice/',
         payment_view.GetTotalOfAddhocAndSubscriptionPlanInvoice.as_view(), name='gettotalofaddhocandsubscriptionplaninvoice'),

    path('getaddhocinvoicebyid/<int:id>/', payment_view.GetAddhocInvoiceById.as_view(), name='getaddhocinvoicebyid'),

    # Search subscription invoice
    path('searchsubscriptioninvoice/', payment_view.SearchSubscriptionInvoice.as_view(), name='searchsubscriptioninvoice'),

    # Get all subscription invoice
    path('getsubscriptioninvoice/', payment_view.GetSubscriptionInvoice.as_view(), name='getsubscriptioninvoice'),

    # Get all Adhoc invoice
    path('getadhocinvoice/', payment_view.GetAdhocInvoice.as_view(), name='getadhocinvoice'),

    # Search Adhoc invoice
    path('searchadhocinvoice/', payment_view.SearchAdhocInvoice.as_view(), name='searchadhocinvoice'),

    # Coupon information

    path('digitalbudgetcategorycouponview/', payment_view.DigitalBudgetCategoryCouponView.as_view(), name='digitalbudgetcategorycouponview'),

    # CreateCoupon
    path('createcouponview/', payment_view.CreateCouponView.as_view(), name='createcouponview'),
    path('createcouponview/<int:pk>/', payment_view.CreateCouponView.as_view(), name='createcouponview'),
    path('getcouponbyid/<int:pk>/', payment_view.GetCouponById.as_view(), name='getcouponbyid'),
    path('couponsuspend/<int:pk>/', payment_view.CouponSuspend.as_view(), name='couponsuspend'),
    path('getallactivecoupons/', payment_view.GetAllActiveCoupons.as_view(), name='getallactivecoupons'),

    # Assign coupon to user
    path('assigncouponview/', payment_view.AssignCouponView.as_view(), name='assigncouponview'),
    path('assigncouponview/<int:pk>/', payment_view.AssignCouponView.as_view(), name='assigncouponview'),

    # get Assign coupon to user by id
    path('getassigncouponbyid/<int:pk>/', payment_view.GetAssignCouponById.as_view(), name='getassigncouponbyid'),

    # Digital Budget
    path('addigitalbudgetview/', payment_view.AddDigitalBudgetView.as_view(), name='addigitalbudgetview'),
    path('removedigitalbudgetview/', payment_view.RemoveDigitalBudgetView.as_view(), name='removedigitalbudgetview'),
    path('getalldigitalbudget/', payment_view.GetAllDigitalBudget.as_view(), name='getalldigitalbudget'),
    path('filterdigitalbudgetbytype/', payment_view.FilterDigitalBudgetByType.as_view(), name='filterdigitalbudgetbytype'),

    # get all transations
    path('alltransation/', payment_view.GetAllTransation.as_view(), name='alltransation'),

    # get user list based on coupon id
    path('getuserbasedoncoupon/', payment_view.GetUserBasedonCoupon.as_view(), name='getuserbasedoncoupon'),

    path('couponusagesview/', payment_view.CouponUsagesView.as_view(), name='couponusagesview'),
    path('activecouponsforuserid/', payment_view.ActiveCouponsForUserId.as_view(), name='activecouponsforuserid'),

    path('getaddocinvoicecoupons/', payment_view.GetAddocInvoiceCoupons.as_view(), name='getaddocinvoicecoupons'),
    path('getuserdigitalwallet/', payment_view.GetUserDigitalWallet.as_view(), name='getuserdigitalwallet'),
    path('getallusercouponuseage/', payment_view.GetAllUserCouponUseage.as_view(), name='getallusercouponuseage'),

    path('getpaymentgatewaycustomertoken/', payment_view.GetPaymentGatewayCustomerToken.as_view(), name='getpaymentgatewaycustomertoken'),

    path('getactivefreebiescoupoun/', payment_view.GetActiveFreebiesCoupoun.as_view(), name='getactivefreebiescoupoun'),
    path('applyfreebiescoupoun/', payment_view.ApplyFreeBiesCoupoun.as_view(), name='applyfreebiescoupoun'),

    path("getsubsbasecustomertoken/", subsbase_view.GetSubsbaseCustomerToken.as_view(), name='getsubsbasecustomertoken'),
    path("getalldataofuserfromsubsbase/", sync.GetAllDataOfUserFromSubsbase.as_view(), name='getalldataofuserfromsubsbase'),
]
