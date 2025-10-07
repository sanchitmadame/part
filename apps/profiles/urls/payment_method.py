from django.urls import path
from apps.profiles.views import payment_method

urlpatterns = [
    path(
        "me/payment-methods/",
        payment_method.UserPaymentMethodListCreateView.as_view(),
        name="user-payment-methods-list-create",
    ),
    path(
        "me/payment-methods/<uuid:payment_method_id>/",
        payment_method.UserPaymentMethodDetailView.as_view(),
        name="user-payment-methods-detail",
    ),
    path(
        "me/payment-methods/assignments/",
        payment_method.UserPaymentMethodAssignmentListCreateView.as_view(),
        name="user-payment-method-assignments",
    ),
    path(
        "me/payment-methods/assignments/set-default/",
        payment_method.SetDefaultPaymentMethodView.as_view(),
        name="user-payment-method-set-default",
    ),
    path(
        "me/payment-methods/assignments/<uuid:assignment_id>/",
        payment_method.UserPaymentMethodAssignmentDetailView.as_view(),
        name="user-payment-method-assignment-detail",
    ),
]
