from datetime import date
from datetime import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import Property, PropertyPurchaseLead
from apps.properties.serializers import PropertyPurchaseLeadSerializer
from apps.referral.models import Coupon, CouponAssignment, Wallet, WalletTransaction
from apps.referral.serializers import CouponSerializer, CouponAssignmentSerializer
from apps.users.notification import EmailNotification
from django.contrib.auth import get_user_model

User = get_user_model()


# get all users based on property
class UserGetAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                raise Exception('Required query-param: property_id.')

            leads = PropertyPurchaseLead.objects.filter(property_id=property_id, purchase_status=2)
            serializer = PropertyPurchaseLeadSerializer(leads, many=True)
            return Response(util.success(self, serializer.data))

        except Property.DoesNotExist:
            return Response(util.error(self, "Property not found."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


# get api only active coupon and not expired
class ActiveCouponsListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            today = date.today()
            active_coupons = Coupon.objects.filter(is_active=True, end_date__gte=today)
            active_coupons_data = CouponSerializer(active_coupons, many=True).data
            return Response(util.success(self, active_coupons_data))
        except Coupon.DoesNotExist:
            return Response(util.error(self, 'No active coupons found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


# get all assign coupon 
class AssignCouponAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            coupon_assignment_id = request.query_params.get('coupon_assignment_id')

            if coupon_assignment_id:
                try:
                    coupon_assignment = CouponAssignment.objects.get(id=coupon_assignment_id)
                    coupon_assignment_data = CouponAssignmentSerializer(coupon_assignment).data
                    return Response(util.success(self, coupon_assignment_data))
                except CouponAssignment.DoesNotExist:
                    return Response(util.error(self, "Assign coupon not found."), status=404)
            else:
                coupon_assignments = CouponAssignment.objects.all().order_by('-id')
                coupon_assignments_data = CouponAssignmentSerializer(coupon_assignments, many=True).data
                return Response(util.success(self, coupon_assignments_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            data = request.data
            user_id = data.get('user_id')
            coupon_id = data.get('coupon_id')
            wallet_id = data.get('wallet_id')

            # Check if the coupon is already assigned to the user
            existing_assignment = CouponAssignment.objects.filter(user=user_id, coupon=coupon_id).exists()

            if existing_assignment:
                return Response(util.error(self, 'Coupon already assigned to the user.'))
            try:
                user_obj = User.objects.get(user_id=user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User not found."))

            try:
                wallet_obj = Wallet.objects.get(id=wallet_id)
            except Wallet.DoesNotExist:
                return Response(util.error(self, "Wallet not found."))

            try:
                coupon_obj = Coupon.objects.get(id=coupon_id)
            except Coupon.DoesNotExist:
                return Response(util.error(self, "Coupon not found."))

            coupon_value = coupon_obj.value * coupon_obj.usages_per_user

            if wallet_obj.final_amount >= coupon_value:
                # Assign the coupon to the user
                obj_coupon_assignment = CouponAssignment.objects.create(
                    user=user_obj,
                    coupon=coupon_obj,
                    assigned_at=datetime.now(),
                    from_wallet=wallet_obj
                )

                # Deduct the coupon value from the wallet
                wallet_obj.final_amount -= coupon_value
                wallet_obj.save()

                WalletTransaction.objects.create(
                    wallet=wallet_obj,
                    transaction_type=0,  # Debit
                    amount=coupon_value,
                    coupon=coupon_obj,
                    user=user_obj,
                    description=f'Assigned coupon {coupon_obj.name} to {user_obj.primary_email}'
                )
                en = EmailNotification()  # Instantiate the EmailNotification class
                data = {
                    'email': user_obj.primary_email,
                    'coupon_code': coupon_obj.code,
                    'coupon_value': coupon_obj.value,
                    'coupon_type': coupon_obj.ctype,
                    'start_date': coupon_obj.start_date,
                    'end_date': coupon_obj.end_date
                }

                en.send_email(user_obj.primary_email, 'Coupon Assign Request Approved', '', 'Assign Coupon', data)
                return Response(util.success(self, 'Coupon assigned successfully.'))
            else:
                return Response(util.error(self, 'Insufficient wallet balance to assign the coupon.'))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def delete(self, request):
        try:
            coupon_assignment_id = request.query_params.get('coupon_assignment_id')
            if not coupon_assignment_id:
                raise Exception('Required query-param: coupon_assignment_id.')

            CouponAssignment.objects.get(id=coupon_assignment_id).delete()
            return Response(util.success(self, 'Coupon assignment deleted successfully.'))
        except CouponAssignment.DoesNotExist:
            return Response(util.error(self, "Assign coupon not found."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            coupon_assignment_id = request.query_params.get('coupon_assignment_id')
            if coupon_assignment_id:
                data = request.data
                new_wallet_id = data.get('wallet_id')

                try:
                    coupon_assignment_obj = CouponAssignment.objects.get(id=coupon_assignment_id)
                except CouponAssignment.DoesNotExist:
                    return Response(util.error(self, "Assign coupon not found."))

                old_wallet_id = coupon_assignment_obj.from_wallet.id

                if old_wallet_id == new_wallet_id:
                    return Response(util.success(self, 'Data already exist.'))

                try:
                    old_wallet_obj = Wallet.objects.get(id=old_wallet_id)
                    new_wallet_obj = Wallet.objects.get(id=new_wallet_id)
                except Wallet.DoesNotExist:
                    return Response(util.error(self, "Wallet not found."))

                coupon_value = coupon_assignment_obj.coupon.value * coupon_assignment_obj.coupon.usages_per_user

                if new_wallet_obj.final_amount >= coupon_value:

                    old_wallet_obj.final_amount += coupon_value
                    old_wallet_obj.save()

                    new_wallet_obj.final_amount -= coupon_value
                    new_wallet_obj.save()

                    coupon_assignment_obj.from_wallet = new_wallet_obj
                    coupon_assignment_obj.save()

                    WalletTransaction.objects.create(
                        wallet=old_wallet_obj,
                        transaction_type=1,  # Credit
                        amount=coupon_value,
                        coupon=coupon_assignment_obj.coupon,
                        user=coupon_assignment_obj.user,
                        description=f'Reverted coupon assignment from {old_wallet_obj.id} to {new_wallet_obj.id}'
                    )
                    WalletTransaction.objects.create(
                        wallet=new_wallet_obj,
                        transaction_type=0,  # Debit
                        amount=coupon_value,
                        coupon=coupon_assignment_obj.coupon,
                        user=coupon_assignment_obj.user,
                        description=f'Assigned coupon {coupon_assignment_obj.coupon.name} to {coupon_assignment_obj.user.primary_email}'
                    )
                    return Response(util.success(self, 'Coupon assignment updated successfully.'))
                else:
                    return Response(util.error(self, 'Insufficient wallet balance to assign the coupon.'))
            else:
                return Response(util.error(self, 'Invalid data.'))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
