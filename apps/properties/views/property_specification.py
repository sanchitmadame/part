from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.master.models import Specification
from apps.properties.models import Property, PropertySpecification
from apps.properties.serializers import PropertySpecificationSerializer


# Property Specification

class PropertySpecificationView(APIView):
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
            property_id = request.query_params.get("property_id")
            if not property_id:
                raise Exception('Required query-param: property_id.')

            prop_spec = PropertySpecification.objects.filter(property_id=property_id)
            prop_spec_data = PropertySpecificationSerializer(prop_spec, many=True).data
            return Response(util.success(self, prop_spec_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            all_recs = []
            for rec in request.data['property_specification_data']:
                prop = Property.objects.get(id=rec['property_id'])
                spec = Specification.objects.get(id=rec["specification_id"])
                prop_spec_add = request.data.get("property_specification_add")

                quantity, is_checked = rec["quantity"], False
                if spec.specification_input_type == "checkbox":
                    quantity, is_checked = "yes", True

                ps = PropertySpecification(property_id=prop, specification_id=spec, is_checked=is_checked, quantity=quantity)
                all_recs.append(ps)
            PropertySpecification.objects.bulk_create(all_recs)
            return Response(util.success(self, "Property Specifications Created Successfully"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            property_id = request.query_params.get("property_id")
            if not property_id:
                raise Exception('Required query-param: property_id.')

            prop = Property.objects.get(id=property_id)

            prop.propertyspecification_set.all().delete()

            all_recs = []
            for rec in request.data['property_specification_data']:
                prop = Property.objects.get(id=property_id)
                spec = Specification.objects.get(id=rec["specification_id"])

                quantity, is_checked = rec["quantity"], False
                if spec.specification_input_type == "checkbox":
                    quantity, is_checked = "yes", True

                ps = PropertySpecification(property_id=prop, specification_id=spec, is_checked=is_checked,quantity=quantity)
                all_recs.append(ps)
            PropertySpecification.objects.bulk_create(all_recs)
            return Response(util.success(self, "Property Specification Updated Successfully"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            specification_id = request.query_params.get("specification_id")
            if not specification_id:
                raise Exception('Required query-param: specification_id')

            PropertySpecification.objects.get(id=specification_id).delete()
            return Response(util.success(self, 'Property specification is successfully deleted'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class PropertySpecificationUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            specification_id = request.GET.get("specification_id")
            if specification_id:
                obj_propertyspecification = PropertySpecification.objects.get(id=specification_id)
                obj_propertyspecification.is_active = not obj_propertyspecification.is_active
                obj_propertyspecification.save()
                return Response(util.success(self, 'Property specification Status updated'))
            else:
                return Response(util.error(self, 'Property specification id required'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))
