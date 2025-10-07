from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.properties.models import PropertyPurchaseLead
from apps.users.serializers import PropertyPurchaseLeadGetSerializer


class ShareHoldersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            leads = PropertyPurchaseLead.objects.filter(purchase_status=2).exclude(is_active_co_owner=False).order_by('id')
            leads_data = PropertyPurchaseLeadGetSerializer(leads, many=True).data
            return Response(util.success(self, leads_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))
        
    def post(self, request):
        try:
            purchaselead_id = request.query_params.get('purchaselead_id')
            if purchaselead_id:
                is_booking_allow = request.data.get('is_booking_allow')            
                prop_purchase_lead = PropertyPurchaseLead.objects.get(id=purchaselead_id)
                prop_purchase_lead.is_booking_allow = is_booking_allow
                prop_purchase_lead.save()
                return Response(util.success(self, 'Status Updated successfully'))
            else:
                return Response(util.error(self, "enter purchase lead id"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))
