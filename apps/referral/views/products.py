from django.db.models import RestrictedError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.referral.models import Products
from apps.referral.serializers import ProductsSerializer


class ProductsAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            serializer = ProductsSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'product created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))

    def get(self, request):
        try:
            product_id = request.query_params.get('product_id')
            if product_id is not None:
                try:
                    product = Products.objects.get(id=product_id)
                    serializer = ProductsSerializer(product)
                except Products.DoesNotExist:
                    return Response(util.error(self, "Product not found."))
            else:
                products = Products.objects.all()
                serializer = ProductsSerializer(products, many=True)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

    def put(self,request):
        try:
            product_id = request.query_params.get('product_id')
            product = Products.objects.get(id=product_id)
            serializer = ProductsSerializer(instance=product, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'product updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong!', str(e)))

    def delete(self, request):
        try:
            product_id = request.query_params.get('product_id')
            product = Products.objects.get(id=product_id)
            product.delete()
            return Response(util.success(self, 'product deleted successfully.'.title()))
        except RestrictedError as e:
            return Response(util.error(self, 'deletion restricted for this record!'.title(), str(e)))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))

