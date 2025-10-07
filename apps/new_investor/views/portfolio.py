from django.shortcuts import render
from django.db.models import Q, RestrictedError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.investor.utils.commons import get_paginated_queryset
from apps.master import util


class CalculatedValueAPIView(APIView):
    def get(self,request,user_id):
        try:
            portfolio_value =   [
                    {
                        "total_portfolio_value":{"total_value":784600,"total_earning":92600,"earing_percent":13.38},
                        "total_return":{"return_percent":13.38,"appreciations":5.18},
                        "monthly_income":{"income":4784,"total_property":17},
                        "investment_share":{"total_share":42,"across_property":17},
                    }
            ]
            data = util.success(self, msg=portfolio_value)
            return Response(data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))
        
class PortfolioHealthAPIView(APIView):
    def get(self,request,user_id):
        try:
            portfolio_health =   [
                    {
                        "portfolio_health_value":87,
                        "excelent":+5,
                        
                    }
            ]
            data = util.success(self, msg=portfolio_health)
            return Response(data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))
        
class AssetsTypeAllocationsAPIView(APIView):
    def get(self,request,user_id):
        try:
            assets_allocation =   [
                    {
                        
                        "commercial":4270000,
                        "residential":2635000,
                        "multi_family":850000,
                    }
            ]
            data = util.success(self, msg=assets_allocation)
            return Response(data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))
        

class GeographicDistributionAPIView(APIView):
    def get(self,request,user_id):
        try:
            portfolio_value =   [
                    {
                        "total_county":17,
                        "country":{"ny":125000,"fl":820000,"co":495000,"ca":50000,"il":820000,"wa":495000},
                    }
            ]
            data = util.success(self, msg=portfolio_value)
            return Response(data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))