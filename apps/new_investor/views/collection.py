from django.shortcuts import render
from django.db.models import Q, RestrictedError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.investor.utils.commons import get_paginated_queryset
from apps.master import util


class SaveCollectionAPIView(APIView):
    def post(self,request):
        try:
            data = request.data
            # serializer = SharePriceMasterWriteSerializer(data)
            if data:
                user_id = data.get("user_id")
                property_id = data.get("property_id")
                
                return Response(util.success(self, 'Property saved in collection successfully.'.title()))
            else:
                pass
                # errors = util.format_serializer_errors(ser_errors=serializer.errors)
                # if 'non_field_errors' in errors:
                #     errors = errors.replace('non_field_errors:', '').title()
                #     return Response(util.error(self, errors, errors))
                # raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))


class MyCollectionAPIView(APIView):
    def get(self,request,user_id):
        try:
            property_list =   [
                    {
                    "amenity":{"bed_count":"3","shower_count":"5","property_area":120},
                    "property_name":"Oakridge Residential Complex Building",
                    "location":"Seattle,WA,South Lake Union",
                    "property_category":"commercial",
                    "current_per_share_price":78500,
                    "original_per_share_price":48500,
                    "growth_rate":10.1,
                    "property_image":["file_path,file_path"],
                    "expected_appreciation":12.3,
                    "expected_rental_yeild":19.8,
                    "funded_ratio":92,
                    "total_investment":1250000,
                    "total_invested":1025000,
                    "minimum_investment_share":1,
                    "maximum_investment_share":10,
                    "property_owner_name":"shapoorji palonji real estate",
                    "property_owner_profile_icon":"file_path"
                    },
            ]
            # paginated_queryset, pagination_details = get_paginated_queryset(queryset=property_list, request=request)
            # # serializer = SharePriceMasterReadSerializer(paginated_queryset, many=True)
            # data = util.success(self, msg=paginated_queryset)
            # data.update(pagination_details)
            data = util.success(self, msg=property_list)
            return Response(data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))
        
class RemoveCollectionAPIView(APIView):
    def post(self,request):
        try:
            data = request.data
            # serializer = SharePriceMasterWriteSerializer(data)
            if data:
                user_id = data.get("user_id")
                property_id = data.get("property_id")
                
                return Response(util.success(self, 'Property remove from collection successfully.'.title()))
            else:
                pass
                # errors = util.format_serializer_errors(ser_errors=serializer.errors)
                # if 'non_field_errors' in errors:
                #     errors = errors.replace('non_field_errors:', '').title()
                #     return Response(util.error(self, errors, errors))
                # raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))