import uuid

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.master.models import RoleMasterCategory, RoleMaster
from apps.master.serializers import RoleMasterCategorySerializer, RoleMasterSerializer


# Role Master Category API
class RoleMasterCategoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            role_master_categories = RoleMasterCategory.objects.all()
            role_master_categories_data = RoleMasterCategorySerializer(role_master_categories, many=True).data
            return Response(util.success(self, role_master_categories_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        try:
            data = request.data
            if RoleMasterCategory.objects.filter(role_master_category_name=data.get('role_master_category_name')).exists():
                return Response(util.error(self, 'RoleMasterCategory already exists'), status=status.HTTP_400_BAD_REQUEST)

            data['role_master_category_id'] = str(uuid.uuid4())
            serializer = RoleMasterCategorySerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'RoleMasterCategory created successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong.', str(e)), status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        try:
            rolecategory_id = request.query_params.get('rolecategory_id')
            if not rolecategory_id:
                return Response(util.error(self, "Required query-param: rolecategory_id."), status=status.HTTP_400_BAD_REQUEST)

            role_master_category = RoleMasterCategory.objects.get(id=rolecategory_id)
            data = request.data
            data['role_master_category_id'] = str(uuid.uuid4())
            serializer = RoleMasterCategorySerializer(data=data, instance=role_master_category, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'RoleMasterCategory updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=status.HTTP_400_BAD_REQUEST)
        except RoleMasterCategory.DoesNotExist as e:
            return Response(util.error(self, "RoleMasterCategory not found", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            rolecategory_id = request.query_params.get('rolecategory_id')
            if not rolecategory_id:
                return Response(util.error(self, "Required query-param: rolecategory_id."), status=status.HTTP_400_BAD_REQUEST)

            role_master_category = RoleMasterCategory.objects.get(id=rolecategory_id)
            role_master_category.delete()
            return Response(util.success(self, "Role Master Category deleted"))
        except RoleMasterCategory.DoesNotExist as e:
            return Response(util.error(self, "RoleMasterCategory not found", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class RoleMasterCategoryGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            rolecategory_id = request.query_params.get('rolecategory_id')
            if not rolecategory_id:
                return Response(util.error(self, ("Required query-param: rolecategory_id")), status=status.HTTP_400_BAD_REQUEST)

            role_master_category = RoleMasterCategory.objects.get(id=rolecategory_id)
            role_master_category_data = RoleMasterCategorySerializer(role_master_category).data
            return Response(util.success(self, role_master_category_data))
        except RoleMasterCategory.DoesNotExist as e:
            return Response(util.error(self, "RoleMasterCategory not found", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class RoleMasterCategoryStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            rolecategory_id = request.GET.get('rolecategory_id')
            if not rolecategory_id:
                return Response(util.error(self, ("Required query-param: rolecategory_id")), status=status.HTTP_400_BAD_REQUEST)

            role_master_category = RoleMasterCategory.objects.get(id=rolecategory_id)
            role_master_category.is_active = not role_master_category.is_active
            role_master_category.save()
            return Response(util.success(self, 'Role Master category Status updated'))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class RoleMasterView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request):
        try:
            obj_rolemaster = RoleMaster.objects.all()
            serializers_rolemaster = RoleMasterSerializer(obj_rolemaster, many=True).data
            return Response(util.success(self, serializers_rolemaster))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        try:
            data = request.data
            if RoleMaster.objects.filter(role_master_name=data.get('role_master_name')).exists():
                return Response(util.error(self, "RoleMaster already exists"), status=status.HTTP_400_BAD_REQUEST)

            data['role_master_id'] = str(uuid.uuid4())
            serializer = RoleMasterSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "RoleMaster created successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        try:
            rolemaster_id = request.query_params.get('rolemaster_id')
            if not rolemaster_id:
                return Response(util.error(self, ("Required query-param: rolemaster_id")), status=status.HTTP_400_BAD_REQUEST)
            role_master = RoleMaster.objects.get(id=rolemaster_id)

            data = request.data

            if RoleMaster.objects.filter(role_master_name=data.get('role_master_name')).exclude(id=rolemaster_id).exists():
                return Response(util.error(self, "RoleMaster already exists"), status=status.HTTP_400_BAD_REQUEST)

            data['role_master_id'] = str(uuid.uuid4())
            serializer = RoleMasterSerializer(data=data, instance=role_master, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "RoleMaster updated successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=status.HTTP_400_BAD_REQUEST)
        except RoleMaster.DoesNotExist as e:
            return Response(util.error(self, "RoleMaster does not found.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            rolemaster_id = request.query_params.get('rolemaster_id')
            if not rolemaster_id:
                return Response(util.error(self, ("Required query-param: rolemaster_id")), status=status.HTTP_400_BAD_REQUEST)

            rolemaster = RoleMaster.objects.get(id=rolemaster_id)
            rolemaster.delete()
            return Response(util.success(self, "RoleMaster deleted successfully."))
        except RoleMaster.DoesNotExist as e:
            return Response(util.error(self, "RoleMaster does not exists.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class RoleMasterGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            rolemaster_id = request.GET.get('rolemaster_id')
            if not rolemaster_id:
                return Response(util.error(self, ("Required query-param: rolemaster_id")), status=status.HTTP_400_BAD_REQUEST)
            rolemaster = RoleMaster.objects.get(id=rolemaster_id)
            rolemaster_data = RoleMasterSerializer(rolemaster).data
            return Response(util.success(self, rolemaster_data))
        except RoleMaster.DoesNotExist as e:
            return Response(util.error(self, "RoleMaster does not found.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)


class RoleMasterStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            rolemaster_id = request.GET.get('rolemaster_id')
            if not rolemaster_id:
                return Response(util.error(self, ("Required query-param: rolemaster_id")), status=status.HTTP_400_BAD_REQUEST)

            obj_rolemaster = RoleMaster.objects.get(id=rolemaster_id)
            obj_rolemaster.is_active = not obj_rolemaster.is_active
            obj_rolemaster.save()
            return Response(util.success(self, 'Role Master Status updated'))
        except RoleMaster.DoesNotExist as e:
            return Response(util.error(self, "RoleMaster does not found.", str(e)), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=status.HTTP_400_BAD_REQUEST)
