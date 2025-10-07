from datetime import date
from datetime import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import PropertyPurchaseLead
from apps.referral.models import Referral, Coupon, Wallet, CouponAssignment, WalletTransaction
from apps.referral.serializers import CouponSerializer
from apps.users.models import UserAuth
from apps.users.notification import EmailNotification
from apps.users.serializers import UserAuthSerializers


class StandardCouponApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            purchaserequest_id = request.query_params.get("purchaserequest_id")
            if not purchaserequest_id:
                raise Exception('Required query-param: purchaserequest_id.')

            obj_purchaselead = PropertyPurchaseLead.objects.get(id=purchaserequest_id)

            user_email = obj_purchaselead.user_auth_id.email

            referral_user = Referral.objects.filter(reffer_to=user_email)
            if referral_user.exists():
                obj_referral_user = Referral.objects.get(reffer_to=user_email)
                obj_reffee_auth_user = UserAuth.objects.get(email=obj_referral_user.reffer_to)
                obj_referral_auth_user = UserAuth.objects.get(id=obj_referral_user.reffer_by.id)
                is_referral_user = True
                serializers_reffee_user = UserAuthSerializers(obj_reffee_auth_user).data
                serializers_referral_user = UserAuthSerializers(obj_referral_auth_user).data

            else:
                is_referral_user = False
                serializers_reffee_user = []
                serializers_referral_user = []

            all_data = {
                "referral_user": serializers_referral_user,
                "reffee_user": serializers_reffee_user,
                "is_referral_user": is_referral_user
            }

            return Response(util.success(self, all_data))
        except PropertyPurchaseLead.DoesNotExist:
            return Response(util.error(self, "Purchase request does not exist"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class StandardCouponView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            obj_coupon = Coupon.objects.filter(
                is_standard_referral_flow_coupon=True,
                end_date__gte=date.today(),  # Include coupons with an end_date in the future or today
                is_active = True
            )
            referral_coupon = []
            reffee_coupon = []

            for coupon in obj_coupon:
                if coupon.reffral_user_type.title == "referrer" or coupon.reffral_user_type.title == "Referrer":
                    reffee_coupon.append(coupon)
                elif coupon.reffral_user_type.title == "Referee" or coupon.reffral_user_type.title == "referee":
                    referral_coupon.append(coupon)

            serializers_referral_coupon = CouponSerializer(referral_coupon, many=True).data
            serializers_reffee_coupon = CouponSerializer(reffee_coupon, many=True).data

            all_data = {
                "referral_coupon": serializers_referral_coupon,
                "reffee_coupon": serializers_reffee_coupon
            }

            return Response(util.success(self, all_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class StandardCouponAssignView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            referral_user_id = data.get('referral_user_id')
            reffee_user_id = data.get('reffee_user_id')
            referral_coupon_id = data.get('referral_coupon_id')
            reffee_coupon_id = data.get('reffee_coupon_id')
            wallet_id = data.get('wallet_id')

            if referral_user_id is not None and referral_coupon_id and reffee_user_id is not None and reffee_coupon_id is not None:
                try:
                    obj_referral_user = UserAuth.objects.get(id=referral_user_id)
                except UserAuth.DoesNotExist:
                    return Response(util.error(self, "Referral User not found."))

                try:
                    obj_reffee_user = UserAuth.objects.get(id=reffee_user_id)
                except UserAuth.DoesNotExist:
                    return Response(util.error(self, "Reffee User not found."))

                try:
                    wallet_obj = Wallet.objects.get(id=wallet_id)
                except Wallet.DoesNotExist:
                    return Response(util.error(self, "Wallet not found."))

                try:
                    referral_coupon_obj = Coupon.objects.get(id=referral_coupon_id)
                except Coupon.DoesNotExist:
                    return Response(util.error(self, "Referral coupon not found."))

                try:
                    reffee_coupon_obj = Coupon.objects.get(id=reffee_coupon_id)
                except Coupon.DoesNotExist:
                    return Response(util.error(self, "Reffee coupon not found."))

                coupon_value = (referral_coupon_obj.value * referral_coupon_obj.usages_per_user) + (
                            reffee_coupon_obj.value * reffee_coupon_obj.usages_per_user)

                if wallet_obj.final_amount >= coupon_value:
                    obj_coupon_assignment_referral = CouponAssignment.objects.create(
                        user=obj_referral_user,
                        coupon=referral_coupon_obj,
                        assigned_at=datetime.now(),
                        from_wallet=wallet_obj)

                    obj_coupon_assignment_reffee = CouponAssignment.objects.create(
                        user=obj_reffee_user,
                        coupon=reffee_coupon_obj,
                        assigned_at=datetime.now(),
                        from_wallet=wallet_obj)

                    wallet_obj.final_amount -= coupon_value
                    wallet_obj.save()

                    WalletTransaction.objects.create(
                        wallet=wallet_obj,
                        transaction_type=0,  # Debit
                        amount=coupon_value,
                        coupon=referral_coupon_obj,
                        user=obj_referral_user,
                        description=f'Assigned coupon {referral_coupon_obj.name} to {obj_referral_user.email}'
                    )

                    WalletTransaction.objects.create(
                        wallet=wallet_obj,
                        transaction_type=0,  # Debit
                        amount=coupon_value,
                        coupon=reffee_coupon_obj,
                        user=obj_reffee_user,
                        description=f'Assigned coupon {reffee_coupon_obj.name} to {obj_reffee_user.email}'
                    )

                    en = EmailNotification()
                    data = {
                        'email': obj_referral_user.email,
                        'coupon_code': referral_coupon_obj.code,
                        'coupon_value': referral_coupon_obj.value,
                        'coupon_type': referral_coupon_obj.ctype,
                        'start_date': referral_coupon_obj.start_date,
                        'end_date': referral_coupon_obj.end_date
                    }
                    en.send_email(obj_referral_user.email, 'Coupon Assign Request Approved', '', 'Assign Coupon', data)

                    en = EmailNotification()
                    data = {
                        'email': obj_reffee_user.email,
                        'coupon_code': reffee_coupon_obj.code,
                        'coupon_value': reffee_coupon_obj.value,
                        'coupon_type': reffee_coupon_obj.ctype,
                        'start_date': reffee_coupon_obj.start_date,
                        'end_date': reffee_coupon_obj.end_date
                    }
                    en.send_email(obj_reffee_user.email, 'Coupon Assign Request Approved', '', 'Assign Coupon', data)

                    return Response(util.success(self, 'Coupon assigned successfully.'))
                else:
                    return Response(util.error(self, 'Insufficient wallet balance to assign the coupon.'))
            else:
                return Response(util.error(self, "Invalid data"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
