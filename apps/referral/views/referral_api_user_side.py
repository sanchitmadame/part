from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import PropertyPurchaseLead
from apps.referral.models import Referral, WalletTransaction
from apps.referral.serializers import ReferralByGetSerializer, ReferralSerializer, ReferralUserSerializer
from django.contrib.auth import get_user_model

User = get_user_model()


class ReferralByGet(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            coustomer_id = request.query_params.get('coustomer_id')
            if not coustomer_id:
                raise Exception('Required query-param: coustomer_id.')
            obj_coustomer = User.objects.get(user_id=coustomer_id)
            obj_referral = Referral.objects.filter(referred_by=obj_coustomer)
            serializers_referral = ReferralByGetSerializer(obj_referral, many=True).data
            return Response(util.success(self, serializers_referral))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class User_reffral_status(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            user_id = request.query_params.get('user_id')
            try:
                user = User.objects.get(user_id=user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User does not exist"))

            Leadobj = PropertyPurchaseLead.objects.filter(user=user, purchase_status=1)
            reffralobj = Referral.objects.filter(reffer_to=user.primary_email)

            if reffralobj.exists() == True and Leadobj.exists() == True:
                data = reffralobj.last()
                serializer = ReferralSerializer(data)
                status = {"is_referred_user": True, 'is_customer': True, "data": serializer.data}
                return Response(util.success(self, status))

            elif reffralobj.exists() == True and Leadobj.exists() == False:
                data = reffralobj.last()
                serializer = ReferralSerializer(data)
                status = {"is_referred_user": True, 'is_customer': False, "data": serializer.data}
                return Response(util.success(self, status))

            elif reffralobj.exists() == False and Leadobj.exists() == True:
                status = {"is_referred_user": False, 'is_customer': True, "data": None}
                return Response(util.success(self, status))

            else:
                status = {"is_referred_user": False, 'is_customer': False, "data": None}
                return Response(util.success(self, status))
        except Exception as e:
            return Response(util.error(self, "Something went wrong", str(e)))


class AllReferralUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            try:
                obj_user = User.objects.get(user_id=user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User does not exist"))

            obj_referral = Referral.objects.filter(referred_by=obj_user)
            referral_user_count = 0
            for obj in obj_referral:
                if User.objects.filter(primary_email=obj.reffer_to):
                    referral_user_count += 1
            serializers_referral = ReferralUserSerializer(obj_referral, many=True).data

            co_owner_user_data = []
            co_owner_user_count = 0
            for referral_id in obj_referral:
                try:
                    obj_user_reffer_to = User.objects.get(primary_email=referral_id.reffer_to)
                    obj_purchaselead = PropertyPurchaseLead.objects.filter(
                        user=obj_user_reffer_to, purchase_status=2
                    )
                    if obj_purchaselead.exists():
                        obj_referral = Referral.objects.get(reffer_to=obj_user_reffer_to, referred_by=obj_user)
                        co_owner_user_data.append(obj_referral)
                        co_owner_user_count += 1

                except:
                    pass

            serializers_co_owner_user = ReferralUserSerializer(co_owner_user_data, many=True).data

            # Retrieve all wallet transactions of type 'Debit' for a specific user
            obj_user_wallet_transactions = WalletTransaction.objects.filter(user=obj_user, transaction_type=0).distinct('coupon')
            total_amount = 0

            # Iterate through each transaction
            for user_wallet_transaction in obj_user_wallet_transactions:
                # Retrieve the last transaction for the current user and coupon
                wallet_transaction = WalletTransaction.objects.get(id=user_wallet_transaction.id)
                amount = wallet_transaction.amount
                total_amount += amount

            all_data = {
                "referral_user_data": serializers_referral,
                "referral_user_count": referral_user_count,
                "co_owner_user_data": serializers_co_owner_user,
                "co_owner_user_count": co_owner_user_count,
                "referral_amount": total_amount,
            }

            return Response(util.success(self, all_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong", str(e)))
