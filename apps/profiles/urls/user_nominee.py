from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.profiles.views.user_nominee import UserNomineeViewSet

router = DefaultRouter()
router.register(r'me/nominees', UserNomineeViewSet, basename='user-nominee')

urlpatterns = [
    path('', include(router.urls)),
] 