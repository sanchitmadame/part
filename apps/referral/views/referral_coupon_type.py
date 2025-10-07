from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.referral.models import ReffralCouponType
from apps.referral.serializers import ReffralCouponTypeSerializer


class ReffralCouponTypeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            coupon_type_id = request.query_params.get('coupontype_id')
            if coupon_type_id:
                reffral_coupon_type = ReffralCouponType.objects.get(id=coupon_type_id)
                reffral_coupon_type_data = ReffralCouponTypeSerializer(reffral_coupon_type).data
                return Response(util.success(self, reffral_coupon_type_data))
            else:
                reffral_coupon_types = ReffralCouponType.objects.all()
                reffral_coupon_types_data = ReffralCouponTypeSerializer(reffral_coupon_types, many=True).data
                return Response(util.success(self, reffral_coupon_types_data))
        except ReffralCouponType.DoesNotExist:
            return Response(util.error(self, 'ReffralCouponType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = ReffralCouponTypeSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "ReffralCouponType created successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            coupon_type_id = request.query_params.get('coupontype_id')
            if not coupon_type_id:
                raise Exception('Required query-param: coupontype_id')

            coupon_type = ReffralCouponType.objects.get(id=coupon_type_id)
            serializer = ReffralCouponTypeSerializer(data=request.data, instance=coupon_type, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "ReffralCouponType updated successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except ReffralCouponType.DoesNotExist:
            return Response(util.error(self, 'ReffralCouponType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            coupon_type_id = request.query_params.get('coupontype_id')
            if not coupon_type_id:
                raise Exception('Required query-param: coupontype_id')

            ReffralCouponType.objects.get(id=coupon_type_id).delete()
            return Response(util.success(self, "ReffralCouponType deleted successfully."))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class ReffralCouponTypeStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            coupon_type_id = request.query_params.get('coupontype_id')
            if not coupon_type_id:
                raise Exception('Required query-param: coupontype_id')

            obj_coupontype = ReffralCouponType.objects.get(id=coupon_type_id)
            obj_coupontype.is_active = not obj_coupontype.is_active
            obj_coupontype.save()
            return Response(util.success(self, "updated successfully"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class ReffralCouponTypeGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            coupon_types = ReffralCouponType.objects.all().exclude(is_active=False)
            coupon_types_data = ReffralCouponTypeSerializer(coupon_types, many=True).data
            return Response(util.success(self, coupon_types_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
