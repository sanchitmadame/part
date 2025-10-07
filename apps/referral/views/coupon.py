from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.referral.models import Coupon, CouponAssignment
from apps.referral.serializers import CouponSerializer, CouponReadSerializer


class CouponView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            search = request.query_params.get('search')
            coupon_id = request.query_params.get('coupon_id')
            if coupon_id is not None:
                try:
                    coupon_data = CouponSerializer(Coupon.objects.get(id=coupon_id)).data
                    return Response(util.success(self, coupon_data))
                except Coupon.DoesNotExist:
                    return Response(util.error(self, "Coupon not found."), status=404)
            elif search:
                items_per_page = 10
                q_object = Q(name__icontains=search) | Q(code__icontains=search) | Q(start_date__icontains=search) | Q(end_date__icontains=search)
                obj_coupon = Coupon.objects.filter(q_object).distinct()
                paginator = PageNumberPagination()
                paginator.page_size = items_per_page
                paginated_queryset = paginator.paginate_queryset(obj_coupon, request)
                total_number_of_coupon = obj_coupon.count()
                serializers_coupon = CouponSerializer(paginated_queryset, many=True).data

                context = {
                    "coupon_list": serializers_coupon,
                    "total_number_of_coupon": int(total_number_of_coupon),
                }
                return Response(util.success(self, context))
            else:
                items_per_page = 10
                obj_coupon = Coupon.objects.all().order_by('id').reverse()
                paginator = PageNumberPagination()
                paginator.page_size = items_per_page
                paginated_queryset = paginator.paginate_queryset(obj_coupon, request)
                total_number_of_coupon = obj_coupon.count()
                serializers_coupon = CouponSerializer(paginated_queryset, many=True).data

                context = {
                    "coupon_list": serializers_coupon,
                    "total_number_of_coupon": int(total_number_of_coupon),
                }
                return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = CouponSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Coupon created successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            coupon_id = request.query_params.get('coupon_id')
            if not coupon_id:
                raise Exception('Required query-param: coupon_id.')

            coupon = Coupon.objects.get(id=coupon_id)
            serializer = CouponSerializer(data=request.data, instance=coupon, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Coupon updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Coupon.DoesNotExist:
            return Response(util.error(self, 'Coupon does not exist'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            coupon_id = request.query_params.get('coupon_id')
            if not coupon_id:
                raise Exception('Required query-param: coupon_id.')
            Coupon.objects.get(id=coupon_id).delete()
            return Response(util.success(self, "coupon deleted successfully"))
        except Coupon.DoesNotExist:
            return Response(util.error(self, 'Coupon does not exist'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


# status update suspend and active status
class CouponSuspendView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            coupon_id = request.query_params.get('coupon_id')
            if not coupon_id:
                raise Exception('Required query-param: coupon_id.')

            coupon = Coupon.objects.get(id=coupon_id)

            if CouponAssignment.objects.filter(coupon=coupon).exists():
                return Response(util.error(self, "Coupon already assigned to user."))

            coupon.is_active = not coupon.is_active
            coupon.save()
            return Response(util.success(self, "Status updated"))

        except Coupon.DoesNotExist:
            return Response(util.error(self, "Coupon not found."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class CouponRentalAPIView(APIView):

    def get(self, request):
        try:
            search = request.query_params.get('search')
            coupon_id = request.query_params.get('coupon_id')

            if coupon_id is not None:
                try:
                    coupon_data = CouponReadSerializer(Coupon.objects.get(id=coupon_id)).data
                    return Response(util.success(self, coupon_data))
                except Coupon.DoesNotExist:
                    return Response(util.error(self, "Coupon not found."), status=404)

            base_queryset = Coupon.objects.filter(product__isnull=False)

            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page

            if search:
                q_object = (
                        Q(name__icontains=search) |
                        Q(code__icontains=search) |
                        Q(start_date__icontains=search) |
                        Q(end_date__icontains=search)
                )
                filtered_coupons = base_queryset.filter(q_object).distinct()
            else:
                filtered_coupons = base_queryset.order_by('-id')

            paginated_queryset = paginator.paginate_queryset(filtered_coupons, request)
            total_number_of_coupon = filtered_coupons.count()
            serializers_coupon = CouponReadSerializer(paginated_queryset, many=True).data

            context = {
                "coupon_list": serializers_coupon,
                "total_number_of_coupon": int(total_number_of_coupon),
            }
            return Response(util.success(self, context))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

