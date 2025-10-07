from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.referral.models import ReffralUserType
from apps.referral.serializers import ReffralUserTypeSerializer


class ReffralUserTypeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            usertype_id = request.query_params.get('reffralusertype_id')
            if usertype_id:
                reffral_user_type = ReffralUserType.objects.get(id=usertype_id)
                reffral_user_type_data = ReffralUserTypeSerializer(reffral_user_type).data
                return Response(util.success(self, reffral_user_type_data))
            else:
                reffral_user_types = ReffralUserType.objects.all().order_by('-id')
                reffral_user_types_data = ReffralUserTypeSerializer(reffral_user_types, many=True).data
                return Response(util.success(self, reffral_user_types_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = ReffralUserTypeSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "ReferralUserType created successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            reffral_user_type_id = request.query_params.get('reffralusertype_id')
            if not reffral_user_type_id:
                raise Exception('Required query-param: reffralusertype_id.')

            reffral_user_type = ReffralUserType.objects.get(id=reffral_user_type_id)
            serializer = ReffralUserTypeSerializer(data=request.data, instance=reffral_user_type, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "ReferralUserType updated successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except ReffralUserType.DoesNotExist:
            return Response(util.error(self, 'ReferralUserType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            reffral_user_type_id = request.query_params.get('reffralusertype_id')
            if not reffral_user_type_id:
                raise Exception('Required query-param: reffralusertype_id.')

            ReffralUserType.objects.get(id=reffral_user_type_id).delete()
            return Response(util.success(self, "ReffralUserType deleted successfully."))
        except ReffralUserType.DoesNotExist:
            return Response(util.error(self, 'ReferralUserType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class ReffralUserTypeStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            reffral_user_type_id = request.query_params.get('reffralusertype_id')
            if not reffral_user_type_id:
                raise Exception('Required query-param: reffralusertype_id.')

            reffral_user_type = ReffralUserType.objects.get(id=reffral_user_type_id)
            reffral_user_type.is_active = not reffral_user_type.is_active
            reffral_user_type.save()
            return Response(util.success(self, "updated successfully"))
        except ReffralUserType.DoesNotExist:
            return Response(util.error(self, 'ReferralUserType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class ReffralUserTypeGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            reffral_user_types = ReffralUserType.objects.all().exclude(is_active=False)
            reffral_user_types_data = ReffralUserTypeSerializer(reffral_user_types, many=True).data
            return Response(util.success(self, reffral_user_types_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
