from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.master.models import Amenities
from apps.properties.models import Property, PropertyAmenity
from apps.properties.serializers import PropertyAmenitySerializer


# Property Amenity
class PropertyAmenityView(APIView):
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
                raise Exception('Required query-param: property_id')

            prop_amenities = PropertyAmenity.objects.filter(property_id=property_id)
            prop_amenities_data = PropertyAmenitySerializer(prop_amenities, many=True).data
            return Response(util.success(self, prop_amenities_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            prop = Property.objects.get(id=request.data["property_id"])

            prop.propertyamenity_set.all().delete()  # deleting all old property-amenities

            all_objs = []
            for property_amenity in request.data['property_amenity_data']:
                amenities = Amenities.objects.get(id=property_amenity["amenity_id"])
                is_checked, quantity = False, property_amenity["quantity"]
                if amenities.amenities_input_type == 'checkbox':
                    is_checked, quantity = True, "yes"
                pa = PropertyAmenity(property=prop, amenities=amenities, is_checked=is_checked, quantity=quantity)
                all_objs.append(pa)

            PropertyAmenity.objects.bulk_create(all_objs)
            return Response(util.success(self, "Property amenities has been added successfully"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            property_id = request.query_params.get("property_id")
            if not property_id:
                raise Exception('Required query-param: property_id')

            prop = Property.objects.get(id=property_id)
            prop.propertyamenity_set.all().delete()  # deleting all old property-amenities
            all_objs = []
            for property_amenity in request.data['property_amenity_data']:
                amenities = Amenities.objects.get(id=property_amenity["amenities_id"])
                is_checked, quantity = False, property_amenity["quantity"]
                if amenities.amenities_input_type == 'checkbox':
                    is_checked = True
                    quantity = "yes"
                pa = PropertyAmenity(property=prop, amenities=amenities, is_checked=is_checked, quantity=quantity)
                all_objs.append(pa)
            PropertyAmenity.objects.bulk_create(all_objs)
            return Response(util.success(self, "Property amenity is successfully update"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def delete(self, request):
        try:
            property_amenity_id = request.query_params.get("propertyamenity_id")
            if not property_amenity_id:
                raise Exception('Required query-param: propertyamenity_id')

            obj_property_amenity = PropertyAmenity.objects.get(id=property_amenity_id).delete()
            return Response(util.success(self, 'Property amenity is successfully deleted'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class PropertyAmenityUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id=None):
        try:
            obj_property_amenity = PropertyAmenity.objects.get(id=id)
            obj_property_amenity.is_active = not obj_property_amenity.is_active
            obj_property_amenity.save()
            return Response(util.success(self, 'Property amenity Status updated'))
        except PropertyAmenity.DoesNotExist:
            return Response(util.error(self, 'Property amenity not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class GetAllPropertyAmenity(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get("property_id")
            if not property_id:
                raise Exception('Required query-param: property_id')
            prop_amenities = PropertyAmenity.objects.filter(property_id=property_id)
            prop_amenities_data = PropertyAmenitySerializer(prop_amenities, many=True).data
            return Response(util.success(self, prop_amenities_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
