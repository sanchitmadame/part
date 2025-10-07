from django.urls import path

from apps.booking.views import booking_type_view
from apps.booking.views import booking_rule_view
from apps.booking.views import maximum_booking_night_count_view
from apps.booking.views import season_view
from apps.booking.views import holiday_view
from apps.booking.views import quotamangement_view
from apps.booking.views import new_booking
from apps.booking.views import booking_view
from apps.booking.views import create_booking
from apps.booking.views import booking_status
from apps.booking.views import booking_eligible
# from apps.booking.previous_code_View import booking_create_revamp
# from apps.booking.previous_code_View import edit_booking_eligible

urlpatterns = [
    # Booking Type
    path('bookingType/', booking_type_view.BookingTypeView.as_view(), name='bookingType'),
    path('bookingType/<int:id>/', booking_type_view.BookingTypeView.as_view(), name='bookingType'),
    # Booking Rule
    path('bookingrule/', booking_rule_view.BookingRuleView.as_view(), name='bookingrule'),
    path('bookingruleupdate/', booking_rule_view.BookingRuleUpdateView.as_view(), name='bookingruleupdate'),
    # get for update
    path('bookingrule/<int:id>', booking_rule_view.BookingRuleView.as_view(), name='bookingrule'),
    # MaximumBookingNights
    path('maximumbookingkights/', maximum_booking_night_count_view.MaximumBookingNightsCountView.as_view(),
         name='maximumbookingkights'),
    path('maximumbookingkights/<int:id>/', maximum_booking_night_count_view.MaximumBookingNightsCountView.as_view(),
         name='maximumbookingkights'),
    # Season
    path('season/', season_view.SeasonView.as_view(), name='season'),
    # HolidayPlan
    path('holidayplan/', holiday_view.HolidayPlanView.as_view(), name='holidayplan'),
    path('update-holiday-plan/', holiday_view.HolidayAPIView.as_view(), name='holidayplan'),
    path('updatesholidayplan/', holiday_view.UpdateStarnightHolidayView.as_view(), name='updatesholidayplan'),
    # Quata Manaegement
    path('quotamangement/', quotamangement_view.QuataManaegementView.as_view(), name='quotamangement'),
    path('quotamangement/<int:id>', quotamangement_view.QuataManaegementView.as_view(), name='quotamangement'),
    path('newbooking/', new_booking.NewBookingView.as_view()),

    # Property Status
    path('availablepropertystatus/', booking_view.PropertyAvailableStatusView.as_view(),
         name='availablepropertystatus'),
    path('allbooking/', create_booking.BookingView.as_view(), name='allbooking'),
    path('allcancelledbooking/', booking_view.AllCancelledBookingView.as_view(), name='allcancelledbooking'),
    path('updatebookingstatus/', booking_status.UpdateBookingStatusView.as_view(), name='updatebookingstatus'),
    path('couponcode/', booking_view.CouponCodeView.as_view(), name='couponcode'),
    path('cancelrequestview/', booking_view.CancelRequestView.as_view(), name='cancelrequestview'),
    path('changestatuscancelapproved/', booking_view.ChangeStatusCancelApproved.as_view(),
         name='changestatuscancelapproved'),
    path('lockcodextension/', booking_view.LockCodeExtensionView.as_view(), name='lockcodextension'),
    path('changestatusextension/', booking_view.ChangeStatusLCExtensionView.as_view(), name='changestatusextension'),
    path('lcextentionrequest/', booking_view.LockCodeExtensionRequestView.as_view(), name='lccextentionrequest'),
    path('requestcodechange/', booking_view.RequestCodeChangeView.as_view()),
    path('requestextendedchange/', booking_view.RequestExtendedChangeView.as_view(), name='requestcodechange'),
    path('userequestforcode/', booking_view.UserRequestForCodeView.as_view(), name='userequestforcode'),
    path('usererequestforcode/', booking_view.UserReRequestForCodeView.as_view(), name='usererequestforcode'),

    # booking eligible 
    path('bookingeligible/', booking_eligible.BookingEligibleView.as_view()),

    path('mybooking/', booking_view.MyBookingView.as_view(), name='mybooking'),
    path('specificbookingcancel/', booking_status.SpecificBookingCancelView.as_view()),
    path('bookingcsvdata/', create_booking.BookingViewCSV.as_view()),
    path('bookingnumberupdate/', create_booking.BookingNumberUpdateView.as_view()),
    path('familymemberbookingstatus/', booking_status.FamilyMemberBookingStatusView.as_view()),

    # path('bookingnewview/', booking_create_revamp.BookingNewView.as_view()),
    # path('bookingfamilymemberview/', BookingFamilymemberView.as_view()),
    # path('EditBookingView/', edit_booking_eligible.EditBookingView.as_view()),

]
