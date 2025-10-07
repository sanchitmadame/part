from rest_framework.views import APIView
from rest_framework.views import Response

from apps.master import util
from rest_framework import status
from apps.master.models import Banner
from apps.master.serializers import BannerSerializer


class BannerView(APIView):

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request):
        try:
            obj_banner = Banner.objects.all().order_by('-id')
            serializer = BannerSerializer(obj_banner, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        try:
            serializer = BannerSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "Banner Added successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(util.error(self, 'something went wrong', str(e)), status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, id=None):
        try:
            Banner.objects.get(id=id).delete()
            return Response(util.success(self, " Banner Deleted successfully"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)
