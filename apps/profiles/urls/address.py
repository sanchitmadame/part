from django.urls import path
from apps.profiles.views.address import AddressDetailView, AddressListCreateView, AddressByTypeView

urlpatterns = [
    path("me/addresses/", AddressListCreateView.as_view(), name="address-list-create"),
    path(
        "me/addresses/<uuid:address_id>/",
        AddressDetailView.as_view(),
        name="address-detail",
    ),
    path(
        "me/addresses/by-type/<str:address_type>/",
        AddressByTypeView.as_view(),
        name="address-by-type",
    ),
]
