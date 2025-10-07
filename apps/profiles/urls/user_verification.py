from rest_framework.routers import DefaultRouter
from apps.profiles.views.user_verification import UserVerificationViewSet

router = DefaultRouter()
# Changed from "me/kyc" to "me/verification" to avoid conflict with KYC document endpoints
router.register(r"me/verification", UserVerificationViewSet, basename="user-verification")

urlpatterns = router.urls
