from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.users.models import UserAuth
from apps.properties.paginetor import MyMorePagination
from apps.referral.models import Wallet, WalletTransaction
from apps.referral.serializers import WalletTransactionSerializer, WalletSerializer


# show all data in table
class WalletTransactionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            transactions = WalletTransaction.objects.all().order_by('-id')
            mypagination = MyMorePagination()
            paginated_queryset = mypagination.paginate_queryset(transactions, request)
            serializer_transactions = WalletTransactionSerializer(paginated_queryset, many=True)
            return Response(util.success(self, serializer_transactions.data))
        except WalletTransaction.DoesNotExist:
            return Response(util.error(self, 'No wallet transactions found.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong.', str(e)), status=400)


class WalletView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            wallets = Wallet.objects.all().order_by('-id')
            wallets_data = WalletSerializer(wallets, many=True).data
            return Response(util.success(self, wallets_data))
        except Exception as e:
            return Response(util.error(self, "Something Went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            data = request.data
            wallet_id = data.get('wallet_id')
            amount = data.get('amount')
            is_credited = data.get('is_credited')
            description = data.get('description')
            user_id = data.get("user")

            try:
                user_obj = UserAuth.objects.get(id=user_id)
            except UserAuth.DoesNotExist:
                return Response(util.error(self, "User not found."))

            try:
                wallet_obj = Wallet.objects.get(id=wallet_id)
            except Wallet.DoesNotExist:
                return Response(util.error(self, "Wallet id not found."))

            if is_credited:  # True
                total_amt = wallet_obj.final_amount + amount
                transaction_type = 1  # Credit
            else:  # False
                total_amt = wallet_obj.final_amount - amount
                if total_amt < 0:
                    return Response(util.error(self, f"Amount should be less than '{wallet_obj.name}' amount"))
                transaction_type = 0  # Debit

            WalletTransaction.objects.create(
                wallet=wallet_obj,
                transaction_type=transaction_type,
                amount=amount,
                description=description
            )

            wallet_obj.final_amount = total_amt
            wallet_obj.description = description
            wallet_obj.user = user_obj
            wallet_obj.save()

            serializer_wallet = WalletSerializer(wallet_obj)
            return Response(util.success(self, serializer_wallet.data))
        except Wallet.DoesNotExist:
            return Response(util.error(self, 'Wallet not found'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
