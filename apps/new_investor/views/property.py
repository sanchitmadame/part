from django.shortcuts import render
from django.db.models import Q, RestrictedError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.investor.utils.commons import get_paginated_queryset
from apps.master import util



class PropertyCategoryAPIView(APIView):
    def get(self, request):
        try:
            data = [
                {
                "category_name":"Residential",
                "categpry_id":1
                },
                {
                "category_name":"Commercial",
                "categpry_id":2
                },
                {
                "category_name":"Industrial",
                "categpry_id":3
                },
            ]
            data = util.success(self, msg=data)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))
        
class PropertyTypeAPIView(APIView):
    def get(self, request):
        try:
            data =  [
                {
                "property_type":"Off-plan",
                "categpry_id":1
                },
                {
                "property_type":"Ready to use/move",
                "categpry_id":2
                },
                {
                "property_type":"Under Construction",
                "categpry_id":3
                },
            ]
            data = util.success(self, msg=data)
            
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))
        

class PriceRatioAPIView(APIView):
    def get(self, request):
        try:
            data = [
                {
                "highest_price":15000,
                },
                {
                "lowest_price":"100000",
                }
            ]
            data = util.success(self, msg=data)
            
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))
        
class PropertyListAPIView(APIView):
    def get(self,request,user_id):
        try:
            property_type = request.query_params.get("type")
            if property_type == "Available":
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
            elif property_type=="Funded":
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
            elif property_type == "Exited":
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
            elif property_type=="Resale":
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
            else:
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
            return Response(util.error('Something Went Wrong!', str(e)))