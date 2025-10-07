from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.master.models import Specification
from apps.master.serializers import SpecificationSerializer


class SpecificationView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            serializer = SpecificationSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Specification created successfully'))
            else:
                error = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=error), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def get(self, request):
        try:
            search_query = request.query_params.get('search', None)
            specification_id = request.query_params.get('specification_id', None)
            if search_query:
                obj_specification = Specification.objects.filter(Q(specification_name__icontains=search_query))
                serializers_specification = SpecificationSerializer(obj_specification, many=True)
                return Response(util.success(self, serializers_specification.data))
            elif specification_id:
                obj_specification = Specification.objects.get(id=specification_id)
                serializers_specification = SpecificationSerializer(obj_specification)
                return Response(util.success(self, serializers_specification.data))
            else:
                obj_specification = Specification.objects.all().order_by('id').reverse()
                serializers_specification = SpecificationSerializer(obj_specification, many=True)
                return Response(util.success(self, serializers_specification.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def put(self, request):
        try:
            specification_id = request.query_params.get('specification_id', None)
            if not specification_id:
                raise Exception('Required query-param: specification_id.')

            specification = Specification.objects.get(pk=specification_id)
            serializer = SpecificationSerializer(data=request.data, instance=specification, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Specification updated successfully'))
            else:
                error = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=error), status=400)
        except Specification.DoesNotExist:
            return Response(util.error(self, 'Specification does not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            specification_id = request.query_params.get('specification_id', None)
            if not specification_id:
                raise Exception('Required query-param: specification_id.')

            specification = Specification.objects.get(id=id)
            if specification.propertyspecification_set.all().exists():
                return Response(util.error(self, "Specification already allocated to property"))
            specification.delete()
            return Response(util.success(self, "Specification deleted successfully"))
        except Specification.DoesNotExist:
            return Response(util.error(self, 'Specification does not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class SpecificationsUser(APIView):
    def get(self, request):
        try:
            search_query = request.GET.get('search', None)
            specification_id = request.GET.get('specification_id', None)

            if search_query:
                obj_specification = Specification.objects.filter(Q(specification_name__icontains=search_query))
                serializers_specification = SpecificationSerializer(obj_specification, many=True)
                return Response(util.success(self, serializers_specification.data))
            elif specification_id:
                obj_specification = Specification.objects.get(id=specification_id)
                serializers_specification = SpecificationSerializer(obj_specification)
                return Response(util.success(self, serializers_specification.data))
            else:
                obj_specification = Specification.objects.all().order_by('id').reverse()
                serializers_specification = SpecificationSerializer(obj_specification, many=True)
                return Response(util.success(self, serializers_specification.data))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class SpecificationGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            obj_specification = Specification.objects.all().exclude(is_active=False)
            serializer_specification = SpecificationSerializer(obj_specification, many=True).data
            return Response(util.success(self, serializer_specification))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class SpecificationStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            specification_id = request.GET.get('specification_id')
            if specification_id:
                obj_specification = Specification.objects.get(id=specification_id)
                obj_specification.is_active = not obj_specification.is_active
                obj_specification.save()
                return Response(util.success(self, 'Specification Updated successfully'))
            else:
                return Response(util.error(self, "enter specification id"))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))
