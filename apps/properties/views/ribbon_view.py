import json

import boto3
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import PropertyRibbon
from apps.properties.serializers import PropertyRibbonSerializers


# Property Ribbons API
class PropertyRibbonsView(APIView):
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
            data = request.data.copy()
            for k, v in data.items():
                if type(v) is str:
                    if v.strip() == '':
                        data[k] = None

            property_id = request.query_params.get('property_id')
            if not property_id:
                raise Exception('Required query-param: property_id')

            data['property_id'] = property_id
            property_ribbon = PropertyRibbon.objects.filter(property_id=property_id).first()
            if property_ribbon:
                serializer = PropertyRibbonSerializers(data=data, instance=property_ribbon, partial=True)
            else:
                serializer = PropertyRibbonSerializers(data=data)

            if serializer.is_valid():
                property_ribbon = serializer.save()
                return Response(util.success(self, PropertyRibbonSerializers(property_ribbon).data))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                raise Exception('Required query-param: property_id')

            property_ribbons = PropertyRibbon.objects.filter(property_id=property_id)
            property_ribbons_data = PropertyRibbonSerializers(property_ribbons, many=True).data
            return Response(util.success(self, property_ribbons_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class getsecrates(APIView):
    def get(self, request):
        try:
            secret_name = "revamp-rds-aws"
            region_name = "eu-central-1"

            session = boto3.session.Session()
            client = session.client(service_name='secretsmanager', region_name=region_name)
            get_secret_value_response = client.get_secret_value(SecretId=secret_name)
            secret = get_secret_value_response['SecretString']
            sec_dict = json.loads(secret)
            return Response(util.success(self, sec_dict))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)