from django.urls import path
from  ..apis.pms_system import PmsSystemView


urlpatterns = [
    path("register-pms/", PmsSystemView.as_view({"post":"register_pms_system"}), name="register-pms")
]


