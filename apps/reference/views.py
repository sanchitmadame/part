import logging

from rest_framework import generics

from .models import Country, Currency, NotificationType, ConsentType, Persona, Profile, AccountRole
from .models import (
    AddressType,
)
from .serializers import (
    AddressTypeSerializer,
    ConsentTypeSerializer,
    CountrySerializer,
    CurrencySerializer,
    NotificationTypeSerializer,
    PersonaSerializer,
    ProfileSerializer,
    AccountRoleSerializer,
)

logger = logging.getLogger(__name__)


class PersonaListView(generics.ListAPIView):
    queryset = Persona.objects.all()
    serializer_class = PersonaSerializer

    def get(self, request, *args, **kwargs):
        logger.debug(
            f"PersonaListView: user {getattr(request.user, 'pk', None)} listing personas",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "PersonaListView: personas listed",
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                "PersonaListView: error listing personas",
                exc_info=True,
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            raise


class ProfileListView(generics.ListAPIView):
    queryset = Profile.objects.select_related("persona").all()
    serializer_class = ProfileSerializer

    def get(self, request, *args, **kwargs):
        logger.debug(
            f"ProfileListView: user {getattr(request.user, 'pk', None)} listing profiles",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "ProfileListView: profiles listed",
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                "ProfileListView: error listing profiles",
                exc_info=True,
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            raise


class CountryListView(generics.ListAPIView):
    queryset = Country.objects.all()
    serializer_class = CountrySerializer

    def get(self, request, *args, **kwargs):
        logger.debug(
            f"CountryListView: user {getattr(request.user, 'pk', None)} listing countries",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "CountryListView: countries listed",
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                "CountryListView: error listing countries",
                exc_info=True,
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            raise


class CurrencyListView(generics.ListAPIView):
    queryset = Currency.objects.all()
    serializer_class = CurrencySerializer

    def get(self, request, *args, **kwargs):
        logger.debug(
            f"CurrencyListView: user {getattr(request.user, 'pk', None)} listing currencies",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "CurrencyListView: currencies listed",
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                "CurrencyListView: error listing currencies",
                exc_info=True,
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            raise


class AddressTypeListView(generics.ListAPIView):
    queryset = AddressType.objects.all()
    serializer_class = AddressTypeSerializer

    def get(self, request, *args, **kwargs):
        logger.debug(
            f"AddressTypeListView: user {getattr(request.user, 'pk', None)} listing address types",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "AddressTypeListView: address types listed",
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                "AddressTypeListView: error listing address types",
                exc_info=True,
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            raise


class NotificationTypeListView(generics.ListAPIView):
    queryset = NotificationType.objects.all()
    serializer_class = NotificationTypeSerializer

    def get(self, request, *args, **kwargs):
        logger.debug(
            f"NotificationTypeListView: user {getattr(request.user, 'pk', None)} listing notification types",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "NotificationTypeListView: notification types listed",
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                "NotificationTypeListView: error listing notification types",
                exc_info=True,
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            raise


class ConsentTypeListView(generics.ListAPIView):
    queryset = ConsentType.objects.all()
    serializer_class = ConsentTypeSerializer

    def get(self, request, *args, **kwargs):
        logger.debug(
            f"ConsentTypeListView: user {getattr(request.user, 'pk', None)} listing consent types",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "ConsentTypeListView: consent types listed",
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                "ConsentTypeListView: error listing consent types",
                exc_info=True,
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            raise

class AccountRoleListView(generics.ListAPIView):
    """GET /api/v3/reference/account-roles/ - List all AccountRoles."""
    
    queryset = AccountRole.objects.select_related("persona").all()
    serializer_class = AccountRoleSerializer

    def get(self, request, *args, **kwargs):
        logger.debug(
            f"AccountRoleListView: user {getattr(request.user, 'pk', None)} listing account roles",
            extra={"request_id": getattr(request, "id", None)},
        )
        try:
            response = super().get(request, *args, **kwargs)
            logger.info(
                "AccountRoleListView: account roles listed",
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "count": len(response.data),
                    "request_id": getattr(request, "id", None),
                },
            )
            return response
        except Exception as e:
            logger.error(
                "AccountRoleListView: error listing account roles",
                exc_info=True,
                extra={
                    "user_id": getattr(request.user, "pk", None),
                    "request_id": getattr(request, "id", None),
                    "error": str(e),
                },
            )
            raise
