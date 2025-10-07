from rest_framework.views import APIView
from rest_framework.views import Response

from apps.master import util
from apps.master.models import Banner
from apps.master.serializers import BannerSerializer


class BannerGetAPI(APIView):
    def get(self, request):
        try:
            obj_banner = Banner.objects.all().last()
            serializer = BannerSerializer(obj_banner)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)
