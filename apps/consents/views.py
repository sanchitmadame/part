import logging

from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from apps.consents.models import UserConsent
from apps.consents.serializers import UserConsentSerializer
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User

logger = logging.getLogger(__name__)


class UserConsentListCreateView(generics.ListCreateAPIView):
    serializer_class = UserConsentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_legacy_user(self):
        try:
            # MIGRATED: Use new User model instead of UserAuth
            legacy_user = User.objects.get(primary_email=self.request.user.primary_email)
            return legacy_user
        except User.DoesNotExist:
            logger.error(
                f"No legacy user found for email={self.request.user.primary_email}"
            )
            return None

    @swagger_auto_schema(
        operation_summary="List all consents and status for the current user",
        responses={200: UserConsentSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        logger.debug(
            f"UserConsentListCreateView: user {request.user.pk} listing consents",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "UserConsentListCreateView: consents listed",
                extra={
                    "user_id": request.user.pk,
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                f"UserConsentListCreateView: Error fetching consents for user {request.user.pk}: {e}",
                exc_info=True,
                extra={
                    "user_id": request.user.pk,
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            return Response(
                {"detail": "Error fetching user consents."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @swagger_auto_schema(
        operation_summary="Grant or revoke consent for a specific type/version",
        request_body=UserConsentSerializer,
        responses={201: UserConsentSerializer()},
    )
    def post(self, request, *args, **kwargs):
        logger.debug(
            f"UserConsentListCreateView: user {request.user.pk} posting consent: {request.data}",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            legacy_user = self.get_legacy_user()
            if not legacy_user:
                logger.error(
                    "UserConsentListCreateView: Cannot create, legacy user not found.",
                    extra={
                        "user_id": request.user.pk,
                        "request_id": getattr(request, "id", None),
                    },
                )
                return Response(
                    {"detail": "Legacy user not found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            serializer = self.get_serializer(data=request.data)
            try:
                serializer.is_valid(raise_exception=True)
            except Exception as e:
                logger.warning(
                    "UserConsentListCreateView: validation error",
                    extra={
                        "user_id": request.user.pk,
                        "data": request.data,
                        "error": str(e),
                        "request_id": getattr(request, "id", None),
                    },
                )
                raise
            serializer.save(user=legacy_user)
            logger.info(
                "UserConsentListCreateView: consent updated",
                extra={
                    "user_id": request.user.pk,
                    "consent_type": request.data.get("consent_type"),
                    "status": request.data.get("status"),
                    "request_id": getattr(request, "id", None),
                },
            )
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(
                f"UserConsentListCreateView: Error posting consent for user {request.user.pk}: {e}",
                exc_info=True,
                extra={
                    "user_id": request.user.pk,
                    "data": request.data,
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            return Response(
                {"detail": "Error updating user consent."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    def get_queryset(self):
        legacy_user = self.get_legacy_user()
        if not legacy_user:
            logger.error(
                "UserConsentListCreateView: Cannot get queryset, legacy user not found."
            )
            return UserConsent.objects.none()
        qs = UserConsent.objects.filter(user=legacy_user)
        logger.debug(
            f"UserConsentListCreateView: get_queryset for legacy user {legacy_user.pk} returns {qs.count()} consents"
        )
        return qs
