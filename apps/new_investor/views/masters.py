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


class InvestmentAccountSetUp(APIView):

    # permission_classes = []

    # def get(self, request):
    #     try:
    #         queryset = SharePriceMaster.objects.all()
    #         paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)
    #         serializer = SharePriceMasterReadSerializer(paginated_queryset, many=True)
    #         data = util.success(self, msg=serializer.data)
    #         data.update(pagination_details)
    #         return Response(data)
    #     except Exception as e:
    #         return Response(util.error('Something Went Wrong!', str(e)))

    def post(self, request):
        try:
            data = request.data
            # serializer = SharePriceMasterWriteSerializer(data)
            if data:
                dob = data.get('dob') #formate must be YYYY-MM-DD
                phone_number = data.get('phone_number')
                passport_number = data.get('passport_number')
                nationality_country = data.get('nationality_country')
                residence_country = data.get('residence_country')
                return Response(util.success(self, 'investment account created successfully.'.title()))
            else:
                pass
                # errors = util.format_serializer_errors(ser_errors=serializer.errors)
                # if 'non_field_errors' in errors:
                #     errors = errors.replace('non_field_errors:', '').title()
                #     return Response(util.error(self, errors, errors))
                # raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))

class KYCVerification(APIView):

    # permission_classes = []

    def get(self, request):
        try:
            data = [{"document_type_name":"Pan Card","id":1},{"document_type_name":"Adhar Card","id":2},{"document_type_name":"License","id":3}]
            data = util.success(self, msg=data)
            
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def post(self, request):
        try:
            data = request.data
            # serializer = SharePriceMasterWriteSerializer(data)
            if data:
                document_type_id = data.get('document_type_id') #formate must be YYYY-MM-DD
                document_file = data.get('document_file')
                address_proof_file = data.get('address_proof_file')
                passport_photo = data.get('passport_photo')
                
                return Response(util.success(self, 'documents uploaded successfully.'.title()))
            else:
                pass
                # errors = util.format_serializer_errors(ser_errors=serializer.errors)
                # if 'non_field_errors' in errors:
                #     errors = errors.replace('non_field_errors:', '').title()
                #     return Response(util.error(self, errors, errors))
                # raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))


class AddBankAccount(APIView):
    def post(self,request):
        try:
            data = request.data
            # serializer = SharePriceMasterWriteSerializer(data)
            if data:
                country_id = data.get('country_id') #formate must be YYYY-MM-DD
                account_type = data.get('account_type')
                account_holder_name = data.get('account_holder_name')
                bank_name = data.get('bank_name')
                account_number = data.get('account_number')
                ifsc_code = data.get('ifsc_code')
                ifsc_code = data.get('user_id')
                
                return Response(util.success(self, 'account details added successfully.'.title()))
            else:
                pass
                # errors = util.format_serializer_errors(ser_errors=serializer.errors)
                # if 'non_field_errors' in errors:
                #     errors = errors.replace('non_field_errors:', '').title()
                #     return Response(util.error(self, errors, errors))
                # raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))
    def put(self,request):
        try:
            data = request.data
            # serializer = SharePriceMasterWriteSerializer(data)
            if data:
                country_id = data.get('country_id') #formate must be YYYY-MM-DD
                account_type = data.get('account_type')
                account_holder_name = data.get('account_holder_name')
                bank_name = data.get('bank_name')
                account_number = data.get('account_number')
                ifsc_code = data.get('ifsc_code')
                user_id = data.get('user_id')
                account_id = data.get('account_id')
                
                return Response(util.success(self, 'account details updated successfully.'.title()))
            else:
                pass
                # errors = util.format_serializer_errors(ser_errors=serializer.errors)
                # if 'non_field_errors' in errors:
                #     errors = errors.replace('non_field_errors:', '').title()
                #     return Response(util.error(self, errors, errors))
                # raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))
    def get(self, request):
        try:
            data = [{"bank_name":"Kotak Mahindra Bank","id":1,"account_name":"**************1234"},{"bank_name":"HDFC Bank","id":1,"account_name":"**************1234"}]
            data = util.success(self, msg=data)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))
        

class AddCardDetails(APIView):
    def post(self,request):
        try:
            data = request.data
            if data:
                account_holder_name = data.get('card_holder_name')
                account_number = data.get('card_number')
                ifsc_code = data.get('expiry_date')
                ifsc_code = data.get('cvv')
                user_id = data.get('user_id')
                
                return Response(util.success(self, 'card details added successfully.'.title()))
            else:
                pass
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))
    def put(self,request):
        try:
            data = request.data
            if data:
                account_holder_name = data.get('card_holder_name')
                account_number = data.get('card_number')
                ifsc_code = data.get('expiry_date')
                ifsc_code = data.get('cvv')
                card_id = data.get('card_id')
                
                return Response(util.success(self, 'card details updated successfully.'.title()))
            else:
                pass
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))
    def get(self, request):
        try:
            data = [{"bank_name":"Kotak Mahindra Bank","id":1,"account_name":"**************1234"},{"bank_name":"HDFC Bank","id":1,"account_name":"**************1234"}]
            data = util.success(self, msg=data)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))