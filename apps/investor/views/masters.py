from django.db.models import Q, RestrictedError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.investor.custom_permissions import IsAdminOrReadOnly
from apps.investor.models import (
    SharePriceMaster, OfferPriceMaster, SharePurchaseLimitMaster, KnowledgeMaster, OnboardingStepMaster, Wallet,
    ProfileStatus, UserOrder
)
from apps.investor.serializers.masters import (
    SharePriceMasterReadSerializer, SharePriceMasterWriteSerializer, OfferPriceMasterReadSerializer,
    OfferPriceMasterWriteSerializer, SharePurchaseLimitMasterWriteSerializer, SharePurchaseLimitMasterReadSerializer,
    KnowledgeMasterSerializer, OnboardingStepMasterSerializer, WalletReadSerializer, WalletWriteSerializer,
    ProfileStatusReadSerializer, ProfileStatusWriteSerializer, UserOrderReadSerializer
)
from apps.investor.utils.commons import get_paginated_queryset
from apps.master import util


class SharePriceMasterAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = SharePriceMaster.objects.all()
            paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)
            serializer = SharePriceMasterReadSerializer(paginated_queryset, many=True)
            data = util.success(self, msg=serializer.data)
            data.update(pagination_details)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def post(self, request):
        try:
            serializer = SharePriceMasterWriteSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'share price created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                if 'non_field_errors' in errors:
                    errors = errors.replace('non_field_errors:', '').title()
                    return Response(util.error(self, errors, errors))
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))


class SharePriceMasterCSVAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = SharePriceMaster.objects.all().order_by('-id')
            serializer = SharePriceMasterReadSerializer(queryset, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class SharePriceMasterDetailAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, pk):
        try:
            share_price = SharePriceMaster.objects.get(pk=pk)
            serializer = SharePriceMasterReadSerializer(share_price)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def put(self, request, pk):
        try:
            share_price = SharePriceMaster.objects.get(pk=pk)
            serializer = SharePriceMasterWriteSerializer(instance=share_price, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'share price updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            share_price = SharePriceMaster.objects.get(pk=pk)
            share_price.delete()
            return Response(util.success(self, 'share price deleted successfully.'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class OfferPriceMasterAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = OfferPriceMaster.objects.all()
            paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)
            serializer = OfferPriceMasterReadSerializer(paginated_queryset, many=True)
            data = util.success(self, msg=serializer.data)
            data.update(pagination_details)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def post(self, request):
        try:
            serializer = OfferPriceMasterWriteSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'offer price created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                if 'non_field_errors' in errors:
                    errors = errors.replace('non_field_errors:', '').title()
                    return Response(util.error(self, errors, errors))
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))


class OfferPriceMasterDetailAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, pk):
        try:
            offer_price = OfferPriceMaster.objects.get(pk=pk)
            serializer = OfferPriceMasterReadSerializer(offer_price)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def put(self, request, pk):
        try:
            offer_price = OfferPriceMaster.objects.get(pk=pk)
            serializer = OfferPriceMasterWriteSerializer(instance=offer_price, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'offer price updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            offer_price = OfferPriceMaster.objects.get(pk=pk)
            offer_price.delete()
            return Response(util.success(self, 'offer price deleted successfully.'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class OfferPriceMasterCSVAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = OfferPriceMaster.objects.all().order_by('-id')
            serializer = OfferPriceMasterReadSerializer(queryset, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class SharePurchaseLimitMasterAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = SharePurchaseLimitMaster.objects.all()
            paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)
            serializer = SharePurchaseLimitMasterReadSerializer(paginated_queryset, many=True)
            data = util.success(self, msg=serializer.data)
            data.update(pagination_details)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def post(self, request):
        try:
            serializer = SharePurchaseLimitMasterWriteSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'share purchase limit created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                if 'already exist' in errors:
                    return Response(util.error(self, errors.replace('property:', '').title()))
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))


class SharePurchaseLimitMasterCSVAPIView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = SharePurchaseLimitMaster.objects.all().order_by('-id')
            serializer = SharePurchaseLimitMasterReadSerializer(queryset, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class SharePurchaseLimitMasterDetailAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, pk):
        try:
            spl = SharePurchaseLimitMaster.objects.get(pk=pk)
            serializer = SharePurchaseLimitMasterReadSerializer(spl)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def put(self, request, pk):
        try:
            spl = SharePurchaseLimitMaster.objects.get(pk=pk)
            serializer = SharePurchaseLimitMasterWriteSerializer(instance=spl, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'share purchase limit updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            spl = SharePurchaseLimitMaster.objects.get(pk=pk)
            spl.delete()
            return Response(util.success(self, 'share purchase limit deleted successfully.'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class KnowledgeMasterAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = KnowledgeMaster.objects.all()
            paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)
            serializer = KnowledgeMasterSerializer(paginated_queryset, many=True)
            data = util.success(self, msg=serializer.data)
            data.update(pagination_details)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def post(self, request):
        try:
            serializer = KnowledgeMasterSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'knowledge master created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))


class KnowledgeMasterDetailAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, pk):
        try:
            knowledge_master = KnowledgeMaster.objects.get(pk=pk)
            serializer = KnowledgeMasterSerializer(knowledge_master)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def put(self, request, pk):
        try:
            knowledge_master = KnowledgeMaster.objects.get(pk=pk)
            serializer = KnowledgeMasterSerializer(instance=knowledge_master, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'knowledge master updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong!', str(e)))

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            knowledge_master = KnowledgeMaster.objects.get(pk=pk)
            knowledge_master.delete()
            return Response(util.success(self, 'knowledge master deleted successfully.'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class KnowledgeMasterCSVAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = KnowledgeMaster.objects.all().order_by('-id')
            serializer = KnowledgeMasterSerializer(queryset, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class OnboardingStepMasterAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            pagination_required = request.query_params.get('pagination_required', 'true')

            if pagination_required == 'false':
                queryset = OnboardingStepMaster.objects.all().order_by('order_number')
                serializer = OnboardingStepMasterSerializer(queryset, many=True)
                data = util.success(self, msg=serializer.data)
            else:
                queryset = OnboardingStepMaster.objects.all().order_by('order_number')
                paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)
                serializer = OnboardingStepMasterSerializer(paginated_queryset, many=True)
                data = util.success(self, msg=serializer.data)
                data.update(pagination_details)

            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def post(self, request):
        try:
            serializer = OnboardingStepMasterSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'onboarding step master created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                if 'already exists' in errors.lower():
                    return Response(util.error(self, 'Record Already Exists.', errors))
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))

class OnboardingStepMasterCSVAPIView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = OnboardingStepMaster.objects.all().order_by('-id')
            serializer = OnboardingStepMasterSerializer(queryset, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class OnboardingStepMasterDetailAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, pk):
        try:
            osm = OnboardingStepMaster.objects.get(pk=pk)
            serializer = OnboardingStepMasterSerializer(osm)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def put(self, request, pk):
        try:
            osm = OnboardingStepMaster.objects.get(pk=pk)
            serializer = OnboardingStepMasterSerializer(instance=osm, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'onboarding step master updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            osm = OnboardingStepMaster.objects.get(pk=pk)
            osm.delete()
            return Response(util.success(self, 'onboarding step master deleted successfully.'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong!', str(e)))


class WalletAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            if user_id:
                queryset = Wallet.objects.get(user_id=user_id)
                serializer = WalletReadSerializer(queryset)
                data = util.success(self, msg=serializer.data)
            else:
                queryset = Wallet.objects.all()
                paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)
                serializer = WalletReadSerializer(paginated_queryset, many=True)
                data = util.success(self, msg=serializer.data)
                data.update(pagination_details)
            return Response(data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong!', str(e)))

    def post(self, request):
        try:
            serializer = WalletWriteSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'wallet created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors).title()
                return Response(util.error(self, errors, errors))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))


class WalletCSVAPIView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = Wallet.objects.all().order_by('-id')
            serializer = WalletReadSerializer(queryset, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))


class WalletDetailAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, pk):
        try:
            wallet = Wallet.objects.get(pk=pk)
            serializer = WalletReadSerializer(wallet)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong!', str(e)))

    def put(self, request, pk):
        try:
            wallet = Wallet.objects.get(pk=pk)
            serializer = WalletWriteSerializer(instance=wallet, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'wallet updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong!', str(e)))

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            wallet = Wallet.objects.get(pk=pk)
            wallet.delete()
            return Response(util.success(self, 'wallet deleted successfully.'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong!', str(e)))


class ProfileStatusAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, user_id):
        try:
            queryset = ProfileStatus.objects.filter(user_id=user_id)
            serializer = ProfileStatusReadSerializer(queryset, many=True)
            data = ProfileStatusReadSerializer.custom_response_data(serializer.data)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))

    def post(self, request, user_id):
        try:
            data = request.data.copy()
            errors = []
            for i in data:
                ps, created = ProfileStatus.objects.get_or_create(user_id=user_id, onboarding_step_id=i['onboarding_step'])
                temp = {
                    'id': ps.id, 'user': user_id, 'onboarding_step': i.get('onboarding_step'), 'status': i.get('status'), 'is_verified': i.get('status') == 'completed'
                }
                serializer = ProfileStatusWriteSerializer(data=temp, instance=ps)
                if serializer.is_valid():
                    serializer.save()
                else:
                    errors.append(serializer.errors)
            if not errors:
                return Response(util.success(self, 'profile status updated successfully.'.title()))
            else:
                return Response(util.error(self, 'something went wrong'.title(), str(errors)))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))

    def delete(self, request, user_id):
        try:
            ProfileStatus.objects.filter(user_id=user_id).delete()
            return Response(util.success(self, msg='profile status deleted successfully'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class ProfileStatusDetailAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, user_id, pk):
        try:
            instance = ProfileStatus.objects.get(user_id=user_id, pk=pk)
            serializer = ProfileStatusReadSerializer(instance)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))

    def put(self, request, user_id, pk):
        try:
            instance = ProfileStatus.objects.get(user_id=user_id, pk=pk)
            serializer = ProfileStatusReadSerializer(instance=instance, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, msg='profile status updated successfully'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))

    def patch(self, request, user_id, pk):
        return self.put(request, user_id, pk)

    def delete(self, request, user_id, pk):
        try:
            instance = ProfileStatus.objects.get(user_id=user_id, pk=pk)
            instance.delete()
            return Response(util.success(self, msg='profile status deleted successfully'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class UserOrderAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            property_id = request.query_params.get('property_id')
            conditions = Q()
            if user_id:
                conditions &= Q(user_id=user_id)
            if property_id:
                conditions &= Q(property_id=property_id)

            queryset = UserOrder.objects.filter(conditions)

            paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)

            serializer = UserOrderReadSerializer(paginated_queryset, many=True)

            data = util.success(self, serializer.data)
            data.update(pagination_details)

            return Response(data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class UserOrderCSVAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = UserOrder.objects.all().order_by('-id')
            serializer = UserOrderReadSerializer(queryset, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))