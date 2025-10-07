from datetime import datetime

from django.utils.timezone import get_current_timezone
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.views.purchase_request import generate_random_alphanumeric_value
from apps.referral.models import Referral
from apps.referral.serializers import AuthUserGetSerializer
from apps.profiles.models import UserProfileDetail
from apps.users.notification import EmailNotification
from django.contrib.auth import get_user_model

User = get_user_model()


class GenerateReferralView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            emails = request.data.get('emails')
            user_id = request.data.get('user_id')
            obj_user = User.objects.get(user_id=user_id)

            for email in emails:
                referral_code = generate_random_alphanumeric_value()
                obj_email = EmailNotification()
                detail = {'email': str(obj_user), 'referral': referral_code}
                refferal_status = obj_email.send_email(email, 'Referral Code', '', 'refferal-code', detail)
                if refferal_status:
                    user_obj = User.objects.get(primary_email=email)
                    user_profile = UserProfileDetail.objects.get(user=user_obj)
                    user_obj.referral_code = referral_code
                    user_obj.is_referrer = True
                    user_profile.save()
                    user_obj.save()
                    data = {'reffer_to': email, 'referral_code': referral_code, 'reffer_by': obj_user.primary_email}

                    if not Referral.objects.filter(reffer_to=email).exists():
                        Referral.objects.create(
                            reffer_to=email,
                            curr_stage="1st",
                            campaign_code="",
                            referral_code="mz82c0",
                            referred_by=obj_user,
                            referral_apply_dt=datetime.now(tz=get_current_timezone()),
                            reffer_status="Pending",
                            is_coupon_allocated=False
                        )

            return Response(util.success(self, "Referral code has been sent successfully"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    # get list of users which are not referral by admin    is_customer
    def get(self, request):
        try:
            email = request.query_params.get('email', None)
            paginator = PageNumberPagination()
            paginator.page_size = 10
            if email:
                users = User.objects.filter(
                    primary_email__icontains=email,
                    is_referrer=False,
                    is_admin=False,
                    is_staff = False
                ).exclude(
                    user_account_type_id__user_type__in=[1, 2]
                ).order_by('-id')
            else :
                users = User.objects.filter(
                    is_referrer=False,
                    is_admin=False,
                    is_staff = False
                ).exclude(
                    user_account_type_id__user_type__in=[1, 2]
                ).order_by('-id')

            total_number_of_users = users.count()
            paginated_queryset = paginator.paginate_queryset(users, request)
            referral_users = AuthUserGetSerializer(paginated_queryset, many=True).data
            context = {
                "referral_users": referral_users,
                "total_number_of_users": int(total_number_of_users)
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class ReferralUsersView(APIView):
    permission_classes = [IsAuthenticated]

    # get list of users which are not referral by admin
    def get(self, request):
        try:
            email = request.query_params.get('email', None)
            paginator = PageNumberPagination()
            paginator.page_size = 10
            if email:
                users = User.objects.filter(
                    primary_email__icontains=email,
                    is_referrer=True,
                    is_admin=False,
                    is_staff = False
                ).exclude(
                    user_account_type_id__user_type__in=[1, 2]
                ).order_by('-id')
            else:
                users = User.objects.filter(
                    is_referrer=True,
                    is_admin=False,
                    is_staff = False
                ).exclude(
                    user_account_type_id__user_type__in=[1, 2]
                ).order_by('-id')

            total_number_of_users = users.count()
            paginated_queryset = paginator.paginate_queryset(users, request)
            referral_users = AuthUserGetSerializer(paginated_queryset, many=True).data
            context = {
                "referral_users": referral_users,
                "total_number_of_users": int(total_number_of_users)
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class ReferralCodeApply(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            referral_code = data.get('referral_code')
            user_id = data.get('user_id')
            user = User.objects.get(user_id=user_id)
            if user.is_referred_user or Referral.objects.filter(reffer_to=user.primary_email).exists():
                return Response(util.error(self, "You are already a referred user."))

            referral_by_user = User.objects.filter(referral_code=referral_code).first()
            if not referral_by_user:
                return Response(util.error(self, "Invalid referral code."))
            if user.user_id == referral_by_user.user_id :
                return Response(util.error(self, "You cannot apply the code to yourself."))

            # Create referral and update user
            Referral.objects.create(
                reffer_to=user.primary_email,
                curr_stage="Stage 2",
                referral_code=referral_code,
                campaign_code="",
                referred_by=referral_by_user,
                referral_apply_dt=datetime.now(tz=get_current_timezone()),
                reffer_status="Pending"
            )
            user.is_referred_user = True
            user.save()

            en = EmailNotification()
            email_status = (
                    en.send_email(
                        user.primary_email, "Successfully Used a Referral Code", "", "referee",
                        data={"username": user.userprofiledetail.first_name or None,
                              "referral": referral_by_user.userprofiledetail.first_name or "Referral"}
                    )
                    and en.send_email(
                    referral_by_user.primary_email, "Referral Code Was Successfully Used", "", "referral",
                    data={"username": referral_by_user.userprofiledetail.first_name or None,
                    "referee": user.userprofiledetail.first_name or "referee"})
            )

            if email_status:
                return Response(util.success(self, "Referral code applied successfully."))
            return Response(util.error(self, "Failed to send email notifications."), status=400)

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def get(self, request):
        try:
            user_id = request.query_params.get('user')
            user = User.objects.get(user_id=user_id)
            # user = User.objects.select_related('userprofiledetail__user').get(user_id=user_id)
            is_referred = False
            name = None
            referral = Referral.objects.filter(reffer_to=user.primary_email).first()
            if referral:
                referral_user = referral.referred_by
                is_referred = True
                name = referral_user.userprofiledetail.first_name if hasattr(user, 'userprofiledetail') and user.userprofiledetail.first_name else None

            data = {
                "name": name,
                "is_referred":is_referred,
            }
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

