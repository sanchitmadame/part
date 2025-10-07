from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Season
from apps.booking.serializers import SeasonSerializers
from apps.master import util


class SeasonView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, foemat=None):
        try:
            s_season_name = request.POST.get('season_name').capitalize()
            s_calender_colour_code = request.POST.get('calender_colour_code')
            img_icon=request.FILES.get('icon')

            if Season.objects.filter(season_name=s_season_name).exists():
                return Response(util.error(self, 'Season is already available'))
            else:
                Season.objects.create(season_name=s_season_name,calender_colour_code=s_calender_colour_code,icon=img_icon)
                return Response(util.success(self, 'Season is successfully created'))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def delete(self, request, format=None):
        try:
            season_id = request.Get.get('season_id')
            if season_id :
                Season.objects.get(id=season_id).delete()
                return Response(util.success(self, 'Season is successfully deleted'))
            else:
                return Response(util.error(self, "Season Id Not Match"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def put(self, request, format=None, id=None):
        try:
            season_id = request.GET.get('season_id')
            if season_id :  
                seasonobj = Season.objects.get(id=season_id)
                s_season_name = request.POST.get('season_name')
                calender_colour_code = request.POST.get('calender_colour_code')
                img_icon=request.FILES.get('icon')
                
                if s_season_name is not None:
                    seasonobj.season_name = s_season_name
                if calender_colour_code is not None:
                    seasonobj.calender_colour_code = calender_colour_code
                if img_icon is not None:
                    seasonobj.icon = img_icon
                seasonobj.save()
                return Response(util.success(self, 'Season successfully udated'))
            else:
                return Response(util.error(self, " Enter season Id "))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def get(self, request, format=None):
        try:
            obj_season = Season.objects.all().order_by("-id")
            serializers_season = SeasonSerializers(obj_season, many=True).data
            return Response(util.success(self, serializers_season))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))



