from rest_framework.routers import DefaultRouter
from apps.profiles.views.user_document import UserDocumentViewSet

router = DefaultRouter()
# Changed from "me/kyc/documents" to "me/documents" to avoid conflict with KYC endpoints
router.register(r"me/documents", UserDocumentViewSet, basename="user-document")

urlpatterns = router.urls
