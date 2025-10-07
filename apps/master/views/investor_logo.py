from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master.models import InvestorsLogo
from apps.master.serializers import InvestorsLogoSerializer
from apps.master import util

class InvestorsLogoAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):
        try:
            if pk:
                investor_logo = InvestorsLogo.objects.get(pk=pk)
                data = InvestorsLogoSerializer(investor_logo).data
            else:
                investor_logos = InvestorsLogo.objects.all().order_by('-id')
                data = InvestorsLogoSerializer(investor_logos, many=True).data
            return Response(util.success(self, data))
        except InvestorsLogo.DoesNotExist:
            return Response(util.error(self, 'InvestorsLogo does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            serializer = InvestorsLogoSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'InvestorsLogo created successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def put(self, request, pk=None):
        try:
            investor_logo = InvestorsLogo.objects.get(pk=pk)
            serializer = InvestorsLogoSerializer(data=request.data, instance=investor_logo, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'InvestorsLogo updated successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except InvestorsLogo.DoesNotExist:
            return Response(util.error(self, 'InvestorsLogo does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def patch(self, request, pk=None):
        return self.put(request, pk)

    def delete(self, request, pk=None):
        try:
            investor_logo = InvestorsLogo.objects.get(pk=pk)
            investor_logo.delete()
            return Response(util.success(self, 'InvestorsLogo deleted successfully'))

        except InvestorsLogo.DoesNotExist:
            return Response(util.error(self, 'InvestorsLogo does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

class InvestorsLogoGetAPIView(APIView):

    def get(self, request):
        try:
            investor_logos = InvestorsLogo.objects.filter(is_active=True).order_by('-id')
            data = InvestorsLogoSerializer(investor_logos, many=True).data
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)
