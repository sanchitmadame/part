
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.properties.models import PropertyPricing, Property
from apps.properties.serializers import PropertyPricingSerializers, PropertyShareSerializers


# Property Price API Views
class PropertyPricingView(APIView):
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
            property_id = request.query_params.get('property_id')
            if not property_id:
                return Response(util.error(self, 'Required query-param: property_id.'), status=400)

            property = Property.objects.get(id=property_id)
            property_pricing = property.propertypricing_set.all().order_by('-id')
            property_share = property.propertyshare if hasattr(property, 'propertyshare') else None
            property_pricing_count = property_pricing.count()
            if property_pricing_count == 0:
                property.is_property_status = False
                property.save()

            serializer_propertypricing = PropertyPricingSerializers(property_pricing, many=True).data
            serializer_propertyshare = PropertyShareSerializers(property_share).data if property_share else {}
            all_data = {
                "property_pricing": serializer_propertypricing,
                "property_share": serializer_propertyshare
            }
            return Response(util.success(self, all_data))
        except Property.DoesNotExist:
            return Response(util.error(self, 'Property does not exist'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = PropertyPricingSerializers(data=request.data)
            PropertyPricingSerializers.is_valid_creation(
                request.data.get('property_id'), request.data.get('country_id'), request.data.get('base_currency')
            )
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Property Pricing created successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def put(self, request):
        try:
            property_id = request.query_params.get('propertypricing_id')
            if not property_id:
                return Response(util.error(self, 'Required query-param: propertypricing_id.'), status=400)

            property_pricing = PropertyPricing.objects.get(id=property_id)
            serializer = PropertyPricingSerializers(data=request.data, instance=property_pricing, partial=True)
            PropertyPricingSerializers.is_valid_updation(property_pricing.property_id, base_currency=request.data.get('base_currency'))
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Property Pricing updated successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except PropertyPricing.DoesNotExist as e:
            return Response(util.error(self, 'PropertyPricing does not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            property_id = request.query_params.get('propertypricing_id')
            if not property_id:
                return Response(util.error(self, 'Required query-param: propertypricing_id.'), status=400)
            PropertyPricing.objects.get(id=property_id).delete()
            return Response(util.success(self, 'PropertyPricing deleted successfully.'))
        except PropertyPricing.DoesNotExist as e:
            return Response(util.error(self, 'PropertyPricing does not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class PropertyPricingStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id=None):
        try:
            property_id = request.query_params.get('propertypricing_id')
            if not property_id:
                return Response(util.error(self, 'Required query-param: propertypricing_id.'), status=400)

            oproperty_pricing = PropertyPricing.objects.get(id=property_id)
            oproperty_pricing.is_active = not oproperty_pricing.is_active
            oproperty_pricing.save()
            return Response(util.success(self, 'Property Pricing Status updated'))
        except PropertyPricing.DoesNotExist:
            return Response(util.error(self, 'Property Pricing not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
