from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master.models import HomeBanner
from apps.master.serializers import HomeBannerSerializer
from apps.master import util

class HomeBannerAPIView(APIView):
        permission_classes = [IsAuthenticated]

        def get(self, request, pk=None):
            try:
                if pk:
                    home_banner = HomeBanner.objects.get(pk=pk)
                    data = HomeBannerSerializer(home_banner).data
                else:
                    home_banners = HomeBanner.objects.all().order_by('-id')
                    data = HomeBannerSerializer(home_banners, many=True).data
                return Response(util.success(self, data))
            except HomeBanner.DoesNotExist:
                return Response(util.error(self, 'HomeBanner does not exist.'), status=404)
            except Exception as e:
                return Response(util.error(self, 'Something went wrong', str(e)), status=400)

        def post(self, request):
            try:
                serializer = HomeBannerSerializer(data=request.data)

                if serializer.is_valid():
                    serializer.save()
                    return Response(util.success(self, 'HomeBanner created successfully'))
                else:
                    errors = util.format_serializer_errors(ser_errors=serializer.errors)
                    raise ValueError(errors)

            except Exception as e:
                return Response(util.error(self, 'Something went wrong', str(e)), status=400)

        def put(self, request, pk=None):
            try:
                home_banner = HomeBanner.objects.get(pk=pk)
                serializer = HomeBannerSerializer(data=request.data, instance=home_banner, partial=True)

                if serializer.is_valid():
                    if serializer.is_valid():
                        if request.data.get('is_active', False):
                            HomeBanner.objects.filter(is_active=True).update(is_active=False)
                    serializer.save()
                    return Response(util.success(self, 'HomeBanner updated successfully'))
                else:
                    errors = util.format_serializer_errors(ser_errors=serializer.errors)
                    raise ValueError(errors)

            except HomeBanner.DoesNotExist:
                return Response(util.error(self, 'HomeBanner does not exist.'), status=404)
            except Exception as e:
                return Response(util.error(self, 'Something went wrong', str(e)), status=400)

        def patch(self, request, pk=None):
            return self.put(request, pk)

        def delete(self, request, pk=None):
            try:
                home_banner = HomeBanner.objects.get(pk=pk)
                home_banner.delete()
                return Response(util.success(self, 'HomeBanner deleted successfully'))

            except HomeBanner.DoesNotExist:
                return Response(util.error(self, 'HomeBanner does not exist.'), status=404)
            except Exception as e:
                return Response(util.error(self, 'Something went wrong', str(e)), status=400)

class HomeBannerGetAPIView(APIView):

    def get(self, request):
        try:
            home_banner = HomeBanner.objects.filter(is_active=True)
            data = HomeBannerSerializer(home_banner, many=True).data
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)
