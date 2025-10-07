import datetime

from django.db.models import Q
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.investor.custom_permissions import IsAdminOrReadOnly
from apps.investor.models import WalletTransaction
from apps.investor.serializers.masters import WalletTransactionReadSerializer
from apps.investor.services.transactions import Transaction
from apps.investor.utils.commons import get_paginated_queryset
from apps.master import util


class WalletRechargeAPIView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def post(self, request, user_id):
        try:
            amount = int(request.data.get('amount'))
            transaction, msg = Transaction.recharge_wallet(user_id=user_id, amount=amount)
            if transaction:
                return Response(util.success(self, f'Wallet Recharge Successfully ({transaction.transaction_number})'))
            else:
                return Response(util.error(self, msg, msg))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class TransactionsHistoryAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    @staticmethod
    def generate_query_conditions(request):
        conditions = Q()
        user_id = request.query_params.get('user_id')
        wallet_id = request.query_params.get('wallet_id')
        status = request.query_params.get('status')
        transaction_type = request.query_params.get('transaction_type')
        transaction_number = request.query_params.get('transaction_number')

        if user_id:
            conditions &= Q(wallet__user_id=user_id)
        if wallet_id:
            conditions &= Q(wallet_id=wallet_id)
        if status:
            conditions &= Q(status__iexact=status)
        if transaction_type:
            conditions &= Q(transaction_type__iexact=transaction_type)
        if transaction_number:
            conditions &= Q(transaction_number__iexact=transaction_number)
        return conditions

    def get(self, request):
        try:
            conditions = self.generate_query_conditions(request)

            queryset = WalletTransaction.objects.filter(conditions)
            paginated_queryset, pagination_details = get_paginated_queryset(queryset=queryset, request=request)
            serializer = WalletTransactionReadSerializer(paginated_queryset, many=True)
            data = util.success(self, serializer.data)
            data.update(pagination_details)
            return Response(data)

        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class TransactionsHistoryCSVAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = WalletTransaction.objects.all().order_by('-id')
            serializer = WalletTransactionReadSerializer(queryset, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))



class SharePurchaseAPIView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def post(self, request, user_id, property_id):
        try:
            number_of_shares = int(request.data['number_of_shares'])
            purchase_date = datetime.datetime.strptime(request.data['purchase_date'], '%Y-%m-%d')
            per_share_price = float(request.data['per_share_price'])
            legal_document = request.data.get('legal_document')
            currency = request.data.get('currency')

            user_order, msg = Transaction.purchase_share(
                user_id, property_id, number_of_shares, purchase_date, per_share_price, legal_document, currency
            )
            if user_order:
                return Response(util.success(self, msg))
            else:
                return Response(util.error(self, msg, msg))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))
