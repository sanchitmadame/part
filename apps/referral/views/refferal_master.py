from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.referral.models import ReffralMaster
from apps.referral.serializers import ReffralMasterSerializer


class ReffralMasterView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            reffral_master_id = request.query_params.get('reffralmaster_id')
            if reffral_master_id:
                obj_reffralmaster = ReffralMaster.objects.get(id=reffral_master_id)
                serializer = ReffralMasterSerializer(obj_reffralmaster)
                return Response(util.success(self, serializer.data))
            else:
                obj = ReffralMaster.objects.all().order_by("-id")
                serializer = ReffralMasterSerializer(obj, many=True)
                return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = ReffralMasterSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "ReffralMaster created successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            reffral_master_id = request.query_params.get('reffralmaster_id')
            if not reffral_master_id:
                raise Exception('Required query-param: reffralmaster_id')

            reffral_master = ReffralMaster.objects.get(id=reffral_master_id)
            serializer = ReffralMasterSerializer(data=request.data, instance=reffral_master, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "ReffralMaster updated successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except ReffralMaster.DoesNotExist:
            return Response(util.error(self, 'ReffralMaster does not exist'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            reffral_master_id = request.query_params.get('reffralmaster_id')
            if not reffral_master_id:
                raise Exception('Required query-param: reffralmaster_id')

            ReffralMaster.objects.get(id=reffral_master_id).delete()
            return Response(util.success(self, "ReffralMaster deleted successfully"))
        except ReffralMaster.DoesNotExist:
            return Response(util.error(self, 'ReffralMaster does not exist'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class ReffralMasterUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            reffral_master_id = request.query_params.get('reffralmaster_id')
            if not reffral_master_id:
                raise Exception('Required query-param: reffralmaster_id')

            obj_reffralmaster = ReffralMaster.objects.get(id=reffral_master_id)
            obj_reffralmaster.is_active = not obj_reffralmaster.is_active
            obj_reffralmaster.save()
            return Response(util.success(self, 'ReffralMaster updated successfully'))
        except ReffralMaster.DoesNotExist:
            return Response(util.error(self, 'ReffralMaster does not exist'), status=404)

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
