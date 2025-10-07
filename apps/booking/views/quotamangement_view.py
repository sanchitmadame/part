from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.views import Response

from apps.booking.models import BookingRule, QuotaManagement, Season
from apps.booking.serializers import QuotaManagementSerializer
from apps.master import util


class QuataManaegementView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        try:
            data = request.data
            booking_rule_id = data.get('bookingrule_id')
            sharepattern = int(data.get('sharepattern'))
            month = int(data.get('month'))
            quotas = data.get('quota')

            obj_booking_rule = BookingRule.objects.get(id=booking_rule_id)
            if QuotaManagement.objects.filter(bookingrule_id=obj_booking_rule, sharepattern=sharepattern,
                                              month=month).exists():
                return Response(
                    util.error(self, "Property Quota for the booking rule, month and share pattern alredy exists!"))
            else:
                for quota_data in quotas:
                    season_id = quota_data.get('season_id')
                    night = int(quota_data.get('nights'))
                    stay = int(quota_data.get('stays'))

                    season = Season.objects.get(id=season_id)

                    QuotaManagement.objects.create(
                        bookingrule_id=obj_booking_rule,
                        sharepattern=sharepattern,
                        month=month,
                        season=season,
                        night=night,
                        stay=stay
                    )
            return Response(util.success(self, "Quota Management add successfully."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def get(self, request, format=None):
        try:
            quotamanagement_id = request.GET.get('quotamanagement_id')
            bookingrule_id = request.GET.get('bookingrule_id')
            sharepattern = request.GET.get('sharepattern')

            if bookingrule_id or sharepattern:
                queryset = QuotaManagement.objects.all().order_by("month")

                if bookingrule_id:
                    queryset = queryset.filter(bookingrule_id=bookingrule_id)
                if sharepattern:
                    queryset = queryset.filter(sharepattern=sharepattern)

                serializer = QuotaManagementSerializer(queryset, many=True)
                return Response(util.success(self, serializer.data))
            elif quotamanagement_id:
                obj_quotamanagement = QuotaManagement.objects.get(id=quotamanagement_id)
                serializer_quotamanagement = QuotaManagementSerializer(obj_quotamanagement).data
                return Response(util.success(self, serializer_quotamanagement))
            else:
                return Response(util.error(self, "At least one of bookingrule_id or sharepattern is required."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def delete(self, request, id=None, format=None):
        try:
            quota = QuotaManagement.objects.get(id=id)
            quota.delete()
            return Response(util.success(self, "QuotaManagement entry deleted successfully"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def put(self, request, format=None):
        try:
            quotamanagement_id = request.GET.get('quotamanagement_id')
            if quotamanagement_id:
                data = request.data
                night = int(data.get('nights'))
                stay = int(data.get('stays'))
                obj_quotamanagement = QuotaManagement.objects.get(id=quotamanagement_id)

                if night != None:
                    obj_quotamanagement.night = night

                if stay != None:
                    obj_quotamanagement.stay = stay

                obj_quotamanagement.save()

                return Response(util.success(self, "Quota Management updated successfully"))
            else:
                return Response(util.error(self, "Enter quotamanagement ID"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))