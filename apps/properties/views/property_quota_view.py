from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import PropertyPurchaseLead, UserQuota
from apps.properties.serializers import PropertyPurchaseLeadActiveCoownerSerializer


class ViewPropertyQuotaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            year = request.query_params.get('year')
            property_id = request.query_params.get('property_id')
            if not(property_id and year):
                raise Exception('Required query-params: year, property_id.')

            property_purchase_lead_obj = PropertyPurchaseLead.objects.filter(
                property_id=property_id, purchase_status=2, is_active_co_owner=True
            )
            serializer = PropertyPurchaseLeadActiveCoownerSerializer(
                property_purchase_lead_obj, many=True, context={'year': year}
            )
            return Response(util.success(self, serializer.data))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            user_quota_id = request.query_params.get('user_quota_id')
            if not user_quota_id:
                raise Exception('Required query-param: user_quota_id')

            user_quota = UserQuota.objects.get(id=user_quota_id)
            available_nights = request.data.get('available_nights', user_quota.available_nights)
            available_stays = request.data.get('available_stays', user_quota.available_stays)

            user_quota.available_nights = available_nights
            user_quota.available_stays = available_stays
            user_quota.save()
            return Response(util.success(self, 'User holiday data updated successfully.'))
        except UserQuota.DoesNotExist:
            return Response(util.error(self, 'UserQuota does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
