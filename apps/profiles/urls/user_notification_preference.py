from rest_framework.routers import DefaultRouter
from apps.profiles.views.user_notification_preference import (
    UserNotificationPreferenceViewSet,
)

router = DefaultRouter()
router.register(
    r"notifications/preferences",
    UserNotificationPreferenceViewSet,
    basename="user-notification-preference",
)

urlpatterns = router.urls
