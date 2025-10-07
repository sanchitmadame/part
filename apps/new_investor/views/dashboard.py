from django.shortcuts import render
from django.db.models import Q, RestrictedError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.investor.utils.commons import get_paginated_queryset
from apps.master import util

# Create your views here.
class PortfolioAPIView(APIView):
    def get(self, request,user_id):
        try:
            data = [
                {
                "gross_balance":0,
                "portfolio_balance":0,
                "annual_ror":0,
                "performance":{
                                "expected_return":10,
                                "monthly":0,
                                "annually":0,
                            }
                }, 
            ]
            data = util.success(self, msg=data)
            
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))
        

class ExperianceSliderAPIView(APIView):
    def get(self, request,user_id):
        try:
            data = [
            {
            "image":"file_path",
            "title":"Experience 12% ROI with our Luxury Beachfront Villas in Bali",
            "cta":"xxx",
            },
            ]
            data = util.success(self, msg=data)
            
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))
        

class TestimonialAPIView(APIView):
    def get(self, request,user_id):
        try:
            data =  [
                        {
                        "image":"file_path",
                        "name":"Jordyn Herwitz",
                        "from_when_investing":"since 2022",
                        "review":"Started with one property in 2022, now I have 8 investments generating $2,400 monthly passive income."
                        }, 
                    ]
            data = util.success(self, msg=data)
            
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))
        
class PortfolioPerformanceAPIView(APIView):
    def get(self,request,user_id):
        try:
            portfolio_data =  [
                {
                "property_name":"Park Avenue Plaza",
                "property_status":"rented",
                "property_value":"1250000",
                "monthly_rent":"4200.",
                "contract_sign_status":"complete",
                "purchase_price":50000,
                "location":"Austin, TX",
                "growth":10,
                }, {
                "property_name":"Ocean Breeze Residences",
                "property_status":"rented",
                "property_value":"1250000",
                "monthly_rent":"4200.",
                "contract_sign_status":"complete",
                "purchase_price":50000,
                "location":"Austin, TX",
                "growth":10,
                },{
                "property_name":"Ocean Breeze Residences",
                "property_status":"rented",
                "property_value":"1250000",
                "monthly_rent":"4200.",
                "contract_sign_status":"complete",
                "purchase_price":50000,
                "location":"Austin, TX",
                "growth":10,
                },
            ]
            # paginated_queryset, pagination_details = get_paginated_queryset(queryset=portfolio_data, request=request)
            # # serializer = SharePriceMasterReadSerializer(paginated_queryset, many=True)
            # data = util.success(self, msg=paginated_queryset)
            # data.update(pagination_details)
            data = util.success(self, msg=portfolio_data)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))
        
    
class LatestTransactionAPIView(APIView):
    def get(self,request,user_id):
        try:
            recent_transactions =   [
                {
                "property_name":"Proerty Sale",
                "card_type":"Visa",
                "bank_name":"ABC Bank",
                "transaction_amount":4200,
                "transactio_status":"credit",
                "purchase_price":50000,
                "location":"Austin, TX",
                "growth":10,
                }, {
                "property_name":"Renovation Loan",
                "card_type":"Mastr Card",
                "bank_name":"XYZ Martgage",
                "transaction_amount":4200,
                "transactio_status":"credit",
                "purchase_price":50000,
                "location":"Austin, TX",
                "growth":10,
                }           
            ],
            data = util.success(self, msg=recent_transactions)
            return Response(data)
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))