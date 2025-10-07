from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.referral.models import Referral
from apps.referral.serializers import ReferralUserSerializer
from apps.users.models import UserAuth
from apps.users.notification import EmailNotification


class ReferralStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            search_email = request.query_params.get('email', None)
            paginator = PageNumberPagination()
            paginator.page_size = 10
            referral = Referral.objects.all().order_by('-id')

            if search_email:
                referral = referral.filter(
                    Q(reffer_to__icontains=search_email) |
                    Q(reffer_by__email__icontains=search_email)
                )

            referral_count = referral.count()
            paginated_queryset = paginator.paginate_queryset(referral, request)
            referral_users = ReferralUserSerializer(paginated_queryset, many=True).data
            context = {
                "referral_users": referral_users,
                "total_number_of_referral": int(referral_count)
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

class ReferralStatusCSVView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            referral = Referral.objects.all().order_by('-id')            
            referral_users = ReferralUserSerializer(referral, many=True).data
            context = {
                "referral_users": referral_users,
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

class SendRefferalByUser(APIView):
    def post(self, request):
        try:
            emails = request.data.get('email')
            user_id = request.data.get('user_id')
            referral = request.data.get('referral')
            reffer_by_user_obj = UserAuth.objects.get(id=user_id)
            detail = {
                'email': str(reffer_by_user_obj.email),
                'referral': referral
            }
            en = EmailNotification()
            for email in emails:

                if not Referral.objects.filter(reffer_to=email).exists():
                    en.send_email(
                        email,
                        f'Welcome to the Partment Community, Referred by {reffer_by_user_obj.email}!',
                        referral,
                        'refferal-code-user',
                        detail
                    )
                    # Referral.objects.create(reffer_to=email, referral_code=referral, reffer_by=reffer_by_user_obj)
            return Response(util.success(self, "Referral code has been sent successfully"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
