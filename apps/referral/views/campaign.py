from datetime import datetime

from django.core.files.uploadedfile import InMemoryUploadedFile
from django.utils import timezone
from django.utils.timezone import get_current_timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.referral.models import ReffralMaster, Campaign, Referral
from apps.referral.serializers import CampaignSerializer
from apps.users.models import UserAuth


class CampaignView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            campaign_id = request.query_params.get('campaign_id')
            referral_master_id = request.query_params.get('referral_master_id')
            if campaign_id:
                campaign = Campaign.objects.get(id=campaign_id)
                campaign_data = CampaignSerializer(campaign).data
                return Response(util.success(self, campaign_data))
            elif referral_master_id:
                obj_referral_master = ReffralMaster.objects.get(id=referral_master_id)
                if obj_referral_master.is_campaign is True:
                    campaigns = Campaign.objects.all().order_by('-id')
                    campaigns_data = CampaignSerializer(campaigns, many=True).data
                return Response(util.success(self, campaigns_data))
            else:
                return Response(util.success(self, "enter campaign id or referral_master id "))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = CampaignSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Campaign created successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            campaign_id = request.query_params.get('campaign_id')
            if not campaign_id:
                raise Exception('Required query-param: campaign_id.')

            data = request.data.copy()

            if not isinstance(data.get('image'), InMemoryUploadedFile):
                data.pop('image', None)

            if not isinstance(data.get('icon'), InMemoryUploadedFile):
                data.pop('icon', None)

            start_timestamp = data.get('start_timestamp', '').strip().lower()
            if start_timestamp == '' or start_timestamp == 'null':
                data.pop('start_timestamp', None)

            end_timestamp = data.get('end_timestamp', '').strip().lower()
            if end_timestamp == '' or end_timestamp == 'null':
                data.pop('end_timestamp', None)

            campaign = Campaign.objects.get(id=campaign_id)
            serializer = CampaignSerializer(data=data, instance=campaign, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Campaign updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)

        except Campaign.DoesNotExist:
            return Response(util.error(self, 'Campaign does not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            campaign_id = request.query_params.get('campaign_id')
            if not campaign_id:
                raise Exception('Required query-param: campaign_id.')

            Campaign.objects.get(id=campaign_id).delete()
            return Response(util.success(self, "Campaign deleted successfully."))

        except Campaign.DoesNotExist:
            return Response(util.error(self, 'Campaign does not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class CampaignUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            campaign_id = request.query_params.get('campaign_id')
            if not campaign_id:
                raise Exception('Required query-param: campaign_id.')

            obj_campaign = Campaign.objects.get(id=campaign_id)
            obj_campaign.is_active = not obj_campaign.is_active
            obj_campaign.save()
            return Response(util.success(self, 'Campaign updated successfully'))

        except Campaign.DoesNotExist:
            return Response(util.error(self, 'Campaign does not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


# Campaign show  all campaign
class CampaignUserGetApi(APIView):
    def get(self, request):
        try:
            current_timestamp = timezone.now()
            campaigns = Campaign.objects.filter(end_timestamp__gt=current_timestamp)
            serializer = CampaignSerializer(campaigns, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class Referral_User(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            id = request.query_params.get('id')
            if not id:
                raise Exception('Required query-param: id.')

            userobj = UserAuth.objects.get(id=id)
            context = {"is_referrer": userobj.is_referrer, "reffral_code": userobj.referral_code}
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


# apply_ref
class Apply_Ref(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            referral = request.data.get('referral')
            user_id = request.data.get('user_id')
            user = UserAuth.objects.get(id=user_id)

            if Campaign.objects.filter(code=referral).exists() and user.is_referred_user is False:
                # reffer_by_user = CustomUser.objects.get(email="chinmaya@partment.co")

                Referral.objects.create(
                    reffer_to=user.email, curr_stage="Stage 2", referral_code="", campaign_code=referral,
                    referral_apply_dt=datetime.now(tz=get_current_timezone()), reffer_status="Pending"
                )
                user.is_referred_user = True
                user.save()
                return Response(util.success(self, "Campaign Code Applied Successfully!"))
            else:
                if user.is_referred_user is False:
                    reffer_by_user = UserAuth.objects.get(referral_code=referral)
                    if reffer_by_user.email == user.email:
                        return Response(util.error(self, "Not Allowed to use self referral code "))
                    else:
                        Referral.objects.create(
                            reffer_to=user.email, curr_stage="Stage 2", referral_code=referral, campaign_code="",
                            reffer_by=reffer_by_user, referral_apply_dt=datetime.now(tz=get_current_timezone()),
                            reffer_status="Pending"
                        )
                        user.is_referred_user = True
                        user.save()
                        return Response(util.success(self, "Referral Code Applied Successfully!"))
                else:
                    return Response(util.error(self, "You Are Already a Referred user!"))
            # return Response(util.error(self, "This referral code is not available or incorrect."))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
