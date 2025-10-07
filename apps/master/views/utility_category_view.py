from django.core.files.uploadedfile import InMemoryUploadedFile
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.master.models import UtilityCategory
from apps.master.serializers import UtilityCategorySerializers


class UtilityCategoryView(APIView):
    # permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request):
        try:
            categories = UtilityCategory.objects.all().order_by('id').reverse()
            categories_data = UtilityCategorySerializers(categories, many=True).data
            return Response(util.success(self, categories_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = UtilityCategorySerializers(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Category created successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def put(self, request):
        try:
            category_id = request.query_params.get('category_id')
            if not category_id:
                return Response(util.error(self, "Required query-param: category_id."))

            data = request.data.copy()
            if not isinstance(data.get('icon'), InMemoryUploadedFile):
                data.pop('icon', None)

            category = UtilityCategory.objects.get(id=category_id)
            serializer = UtilityCategorySerializers(data=data, instance=category, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "category updated successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except UtilityCategory.DoesNotExist as e:
            return Response(util.error(self, "Category does not found.", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            category_id = request.query_params.get('category_id')
            if not category_id:
                return Response(util.error(self, "Required query-param: category-id."))
            category = UtilityCategory.objects.get(id=category_id)
            category.delete()
            return Response(util.success(self, "category deleted successfully"))
        except UtilityCategory.DoesNotExist as e:
            return Response(util.error(self, "Category does not found.", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CategoryView(APIView):
    def get(self, request):
        try:
            category_id = request.query_params.get('category_id')
            if not category_id:
                return Response(util.error(self, "Required query-param: category-id."))
            category = UtilityCategory.objects.get(id=category_id)
            serializer = UtilityCategorySerializers(category)
            return Response(util.success(self, serializer.data))
        except UtilityCategory.DoesNotExist as e:
            return Response(util.error(self, "Category does not found.", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CategoryStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            category_id = request.query_params.get('category_id')
            if not category_id:
                return Response(util.error(self, "Required query-param: category-id."))
            category = UtilityCategory.objects.get(id=category_id)
            category.is_active = not category.is_active
            category.save()
            return Response(util.success(self, 'category Status updated'))
        except UtilityCategory.DoesNotExist as e:
            return Response(util.error(self, "Category does not found.", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))