from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.views import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.master.models import SharePattern
from apps.master.serializers import SharePatternSerializer


class SharePatternView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            obj_sharepattern = SharePattern.objects.all().order_by('sharepattern')
            serializers = SharePatternSerializer(obj_sharepattern, many=True)
            return Response(util.success(self, (serializers.data)))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def post(self, request):
        try:
            i_sharepattern = request.data.get('sharepattern')
            if SharePattern.objects.filter(sharepattern=i_sharepattern).exists():
                return Response(util.error(self, 'SharePattern already exists'), status=400)
            else:
                SharePattern.objects.create(sharepattern=i_sharepattern)
                return Response(util.success(self, 'SharePattern added successfully'))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def put(self, request):
        try:
            sharepattern_id = request.query_params.get('sharepattern_id')
            if not sharepattern_id:
                return Response(util.error(self, 'Required query-param: sharepattern_id'), status=400)

            share_pattern = SharePattern.objects.get(id=sharepattern_id)
            sharepattern_value = request.data.get('sharepattern')
            if SharePattern.objects.filter(~Q(id=sharepattern_id) & Q(sharepattern=sharepattern_value)).exists():
                return Response(util.error(self, 'SharePattern already exists'), status=400)

            share_pattern.sharepattern = sharepattern_value
            share_pattern.save()
            return Response(util.success(self, 'SharePattern updated successfully'))
        except SharePattern.DoesNotExist:
            return Response(util.error(self, 'SharePattern not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            sharepattern_id = request.query_params.get('sharepattern_id')
            if not sharepattern_id:
                return Response(util.error(self, 'Required query-param: sharepattern_id'), status=400)

            sharepattern_instance = SharePattern.objects.get(id=sharepattern_id)
            sharepattern_instance.delete()
            return Response(util.success(self, 'SharePattern deleted successfully'))
        except SharePattern.DoesNotExist as e:
            return Response(util.error(self, 'SharePattern not found', str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class UpdateStatusSharePattern(APIView):

    def get(self, request):
        try:
            sharepattern_id = request.query_params.get('sharepattern_id')
            if not sharepattern_id:
                return Response(util.error(self, 'Required query-param: sharepattern_id'), status=400)

            sharepattern_instance = SharePattern.objects.get(id=sharepattern_id)
            sharepattern_instance.is_active = not sharepattern_instance.is_active
            sharepattern_instance.save()
            return Response(util.success(self, "Status updated"))
        except SharePattern.DoesNotExist as e:
            return Response(util.error(self, 'SharePattern not found', str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))
