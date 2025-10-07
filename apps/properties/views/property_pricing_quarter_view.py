from datetime import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import Property, PropertyPricing, PropertyQuoterlySharePricing, PropertyPurchaseLead
from apps.properties.serializers import (
    PropertyQuoterlySharePricingSerializer, PropertyQuoterlySharePricingWriteSerializer
)
from django.contrib.auth import get_user_model

User = get_user_model()


class PropertyPricingQuarterView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            year = request.query_params.get('year')
            if not property_id and not year:
                raise Exception('Both property_id and year are required')

            pqsps = PropertyQuoterlySharePricing.objects.filter(property_id=property_id, year=year)
            if pqsps.exists():
                pqsps_data = PropertyQuoterlySharePricingSerializer(pqsps, many=True).data
                return Response(util.success(self, pqsps_data))
            else:
                data = [{
                    "property_id": None, "currency_id": None,
                    "year": None,
                    "quarter1_per_share_amount": None,
                    "quarter2_per_share_amount": None,
                    "quarter3_per_share_amount": None,
                    "quarter4_per_share_amount": None,
                }]
                return Response(util.success(self, data))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            existing_instance = PropertyQuoterlySharePricing.objects.filter(
                property_id=request.data.get('property_id'), year=request.data.get('year')
            ).first()

            if existing_instance:
                serializer = PropertyQuoterlySharePricingWriteSerializer(data=request.data, instance=existing_instance, partial=True)
                msg = 'updated'
            else:
                serializer = PropertyQuoterlySharePricingWriteSerializer(data=request.data)
                msg = 'created'

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, f"QuarterlyPrice {msg} successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class PropertyQuoterlySharePricingAllView(APIView):

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                raise Exception('Required query-param: property_id.')

            pqsps = PropertyQuoterlySharePricing.objects.filter(property_id=property_id).order_by('year')

            if pqsps.exists():
                # Calculate sum of quarters for each year
                serialized_data = []
                for obj in pqsps:
                    total_quarters = obj.quarter1_per_share_amount + obj.quarter2_per_share_amount + obj.quarter3_per_share_amount + obj.quarter4_per_share_amount + obj.rental_quarter1_per_share_amount + obj.rental_quarter2_per_share_amount + obj.rental_quarter3_per_share_amount + obj.rental_quarter4_per_share_amount
                    serialized_data.append({
                        'id': obj.id,
                        'property_id': obj.property_id.id,
                        'currency': obj.currency_id.id,
                        'year': obj.year,
                        'total_quarters': total_quarters,
                        'quarter1_per_share_amount': obj.quarter1_per_share_amount,
                        'quarter2_per_share_amount': obj.quarter2_per_share_amount,
                        'quarter3_per_share_amount': obj.quarter3_per_share_amount,
                        'quarter4_per_share_amount': obj.quarter4_per_share_amount,

                    })

                return Response(util.success(self, serialized_data))
            else:
                return Response(util.error(self, 'PropertyQuoterlySharePricing not found'), status=404)
        except Exception as e:
            return Response(util.error(self, str(e)), status=400)


class AverageOfPropertyQuoterlySharePricingView(APIView):
    permission_classes = [IsAuthenticated]

    # def get(self, request, format=None):
    #     try:
    #         property_id = request.GET.get('property_id')
    #         user_auth_id = request.GET.get('user_auth_id')
    #         current_year = datetime.now().year
    #         obj_property = Property.objects.get(id =property_id)
    #         obj_user_auth = UserAuth.objects.get(id = user_auth_id)

    #         obj_purchaselead = PropertyPurchaseLead.objects.get(property_id = obj_property ,user_auth_id = obj_user_auth, purchase_status=2)
    #         purchase_price = obj_purchaselead.closing_price
    #         closing_date = obj_purchaselead.closing_date
    #         purchase_year = closing_date.year
    #         last_quarter_price = []

    #         # property_quoterly_share_pricing = PropertyQuoterlySharePricing.objects.filter(property_id=obj_property,year=current_year).first()

    #         purchase_year_loop = purchase_year
    #         difference_year_property_quoterly_share_pricing = current_year - purchase_year + 1
    #         for item in range(difference_year_property_quoterly_share_pricing) :

    #             property_quoterly_share_pricing_obj = PropertyQuoterlySharePricing.objects.filter(property_id=obj_property,year=purchase_year_loop).exists()
    #             if property_quoterly_share_pricing_obj :
    #                 property_quoterly_share_pricing = PropertyQuoterlySharePricing.objects.get(property_id=obj_property,year=purchase_year_loop)
    #             else:
    #                 pass

    #             purchase_year_loop += 1

    #         if property_quoterly_share_pricing :

    #             if property_quoterly_share_pricing.quarter1_per_share_amount != None and property_quoterly_share_pricing.quarter2_per_share_amount != None and property_quoterly_share_pricing.quarter3_per_share_amount != None and property_quoterly_share_pricing.quarter4_per_share_amount != None:
    #                 percentage = ((property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price)/purchase_price) * 100
    #                 price = property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price

    #             elif property_quoterly_share_pricing.quarter1_per_share_amount != None and property_quoterly_share_pricing.quarter2_per_share_amount != None and property_quoterly_share_pricing.quarter3_per_share_amount != None and property_quoterly_share_pricing.quarter4_per_share_amount == None :
    #                 percentage = ((property_quoterly_share_pricing.quarter3_per_share_amount - purchase_price)/purchase_price) * 100
    #                 price = property_quoterly_share_pricing.quarter3_per_share_amount - purchase_price

    #             elif property_quoterly_share_pricing.quarter1_per_share_amount != None and property_quoterly_share_pricing.quarter2_per_share_amount != None and property_quoterly_share_pricing.quarter3_per_share_amount == None and property_quoterly_share_pricing.quarter4_per_share_amount == None :
    #                 percentage = ((property_quoterly_share_pricing.quarter2_per_share_amount - purchase_price)/purchase_price) * 100
    #                 price = property_quoterly_share_pricing.quarter2_per_share_amount - purchase_price

    #             elif property_quoterly_share_pricing.quarter1_per_share_amount != None and property_quoterly_share_pricing.quarter2_per_share_amount == None and property_quoterly_share_pricing.quarter3_per_share_amount == None and property_quoterly_share_pricing.quarter4_per_share_amount == None:
    #                 percentage = ((property_quoterly_share_pricing.quarter1_per_share_amount - purchase_price)/purchase_price) * 100
    #                 price = property_quoterly_share_pricing.quarter1_per_share_amount - purchase_price

    #             elif property_quoterly_share_pricing.quarter1_per_share_amount == None and property_quoterly_share_pricing.quarter2_per_share_amount == None and property_quoterly_share_pricing.quarter3_per_share_amount == None and property_quoterly_share_pricing.quarter4_per_share_amount == None:

    #                 old_year = current_year - 1
    #                 property_quoterly_share_pricing_old = PropertyQuoterlySharePricing.objects.get(property_id=obj_property,year=old_year)

    #                 if property_quoterly_share_pricing_old.quarter1_per_share_amount != None and property_quoterly_share_pricing_old.quarter2_per_share_amount != None and property_quoterly_share_pricing_old.quarter3_per_share_amount != None and property_quoterly_share_pricing_old.quarter4_per_share_amount != None:
    #                     percentage = ((property_quoterly_share_pricing_old.quarter4_per_share_amount - purchase_price)/purchase_price) * 100
    #                     price = property_quoterly_share_pricing_old.quarter4_per_share_amount - purchase_price

    #                 elif property_quoterly_share_pricing_old.quarter1_per_share_amount != None and property_quoterly_share_pricing_old.quarter2_per_share_amount != None and property_quoterly_share_pricing_old.quarter3_per_share_amount != None and property_quoterly_share_pricing_old.quarter4_per_share_amount == None :
    #                     percentage = ((property_quoterly_share_pricing_old.quarter3_per_share_amount - purchase_price)/purchase_price) * 100
    #                     price = property_quoterly_share_pricing_old.quarter3_per_share_amount - purchase_price

    #                 elif property_quoterly_share_pricing_old.quarter1_per_share_amount != None and property_quoterly_share_pricing_old.quarter2_per_share_amount != None and property_quoterly_share_pricing_old.quarter3_per_share_amount == None and property_quoterly_share_pricing_old.quarter4_per_share_amount == None :
    #                     percentage = ((property_quoterly_share_pricing_old.quarter2_per_share_amount - purchase_price)/purchase_price) * 100
    #                     price = property_quoterly_share_pricing_old.quarter2_per_share_amount - purchase_price

    #                 elif property_quoterly_share_pricing_old.quarter1_per_share_amount != None and property_quoterly_share_pricing_old.quarter2_per_share_amount == None and property_quoterly_share_pricing_old.quarter3_per_share_amount == None and property_quoterly_share_pricing_old.quarter4_per_share_amount == None:
    #                     percentage = ((property_quoterly_share_pricing_old.quarter1_per_share_amount - purchase_price)/purchase_price) * 100
    #                     price = property_quoterly_share_pricing_old.quarter1_per_share_amount - purchase_price

    #         else :
    #             all_data = {
    #                     "appriciation_percentage" :  None,
    #                     "appriciation_price" : None,
    #                     "last_quarter_price" : []
    #                 }
    #             return Response(util.success(self, all_data))

    #         difference_year = current_year - purchase_year +1
    #         purchase_year_loop = purchase_year

    #         for item in range(difference_year) :   # 2023 >= 2021 2022 2023

    #             if PropertyQuoterlySharePricing.objects.filter(property_id=obj_property,year=purchase_year_loop).exists():

    #                 property_quoterly_share_pricing = PropertyQuoterlySharePricing.objects.get(property_id=obj_property,year=purchase_year_loop)

    #                 if property_quoterly_share_pricing.quarter1_per_share_amount != 0 :
    #                     final_value = property_quoterly_share_pricing.quarter1_per_share_amount

    #                 if property_quoterly_share_pricing.quarter2_per_share_amount != 0 :
    #                     final_value = property_quoterly_share_pricing.quarter2_per_share_amount

    #                 if property_quoterly_share_pricing.quarter3_per_share_amount != 0 :
    #                     final_value = property_quoterly_share_pricing.quarter3_per_share_amount

    #                 if property_quoterly_share_pricing.quarter4_per_share_amount != 0 :
    #                     final_value = property_quoterly_share_pricing.quarter4_per_share_amount

    #             else :
    #                 final_value = 0

    #             data = {
    #                 "year" : purchase_year_loop,
    #                 "final_value":final_value
    #             }
    #             last_quarter_price.append(data)
    #             current_year+=1
    #             purchase_year_loop += 1

    #         if percentage < 0 :
    #             percentage = 0

    #         if price < 0 :
    #             price = 0

    #         all_data = {
    #                     "appriciation_percentage" :  round (percentage,2),
    #                     "appriciation_price" : price,
    #                     "last_quarter_price" : last_quarter_price
    #                 }

    #         return Response(util.success(self, all_data))

    #     except Exception as e:
    #         all_data = {
    #                     "appriciation_percentage" :  None,
    #                     "appriciation_price" : None,
    #                     "last_quarter_price" : []
    #                 }
    #         return Response(util.success(self, all_data))

    def get(self, request, format=None):
        try:
            property_id = request.GET.get('property_id')
            user_id = request.GET.get('user_id')
            current_year = datetime.now().year
            current_date = datetime.now()
            current_month = current_date.month
            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property does not exist"))

            try:
                base_currency_property_pricing = PropertyPricing.objects.get(property_id=obj_property,
                                                                             base_currency=True)
            except PropertyPricing.DoesNotExist:
                return Response(util.error(self, "Property base currency not added"))

            try:
                obj_user = User.objects.get(user_id=user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User does not exist"))

            try:
                obj_purchaselead = PropertyPurchaseLead.objects.get(
                    property_id=obj_property, user=obj_user, purchase_status=2
                )
            except PropertyPurchaseLead.DoesNotExist:
                return Response(util.error(self, "Property PurchaseLead does not exist"))

            purchase_price = obj_purchaselead.closing_price
            closing_date = obj_purchaselead.closing_date
            purchase_year = closing_date.year
            purchase_month = closing_date.month
            purchase_quoter = None

            last_quarter_price = []

            if obj_purchaselead:

                if closing_date.month == 1 or closing_date.month == 2 or closing_date.month == 3:

                    data = {
                        "year": 'Q1\'' + str(purchase_year),
                        "final_value": purchase_price
                    }
                    purchase_quoter = "Q1"
                    last_quarter_price.append(data)

                elif closing_date.month == 4 or closing_date.month == 5 or closing_date.month == 6:

                    data = {
                        "year": 'Q2\'' + str(purchase_year),
                        "final_value": purchase_price
                    }
                    purchase_quoter = "Q2"
                    last_quarter_price.append(data)

                elif closing_date.month == 7 or closing_date.month == 8 or closing_date.month == 9:

                    data = {
                        "year": 'Q3\'' + str(purchase_year),
                        "final_value": purchase_price
                    }
                    purchase_quoter = "Q3"
                    last_quarter_price.append(data)

                elif closing_date.month == 10 or closing_date.month == 11 or closing_date.month == 12:

                    data = {
                        "year": 'Q4\'' + str(purchase_year),
                        "final_value": purchase_price
                    }
                    purchase_quoter = "Q4"
                    last_quarter_price.append(data)

            property_quoterly_share_pricing_obj = PropertyQuoterlySharePricing.objects.filter(property_id=obj_property,
                                                                                              year=purchase_year).exists()

            if property_quoterly_share_pricing_obj:

                property_quoterly_share_pricing = PropertyQuoterlySharePricing.objects.get(property_id=obj_property,
                                                                                           year=purchase_year)

                if closing_date.month == 1 or closing_date.month == 2 or closing_date.month == 3:

                    if property_quoterly_share_pricing.quarter2_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter2_per_share_amount
                        data = {
                            "year": 'Q2\'' + str(purchase_year),
                            "final_value": final_value
                        }
                    last_quarter_price.append(data)

                    if property_quoterly_share_pricing.quarter3_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter3_per_share_amount
                        data = {
                            "year": 'Q3\'' + str(purchase_year),
                            "final_value": final_value
                        }
                    last_quarter_price.append(data)

                    if property_quoterly_share_pricing.quarter4_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter4_per_share_amount
                        data = {
                            "year": 'Q4\'' + str(purchase_year),
                            "final_value": final_value
                        }
                    last_quarter_price.append(data)

                elif closing_date.month == 4 or closing_date.month == 5 or closing_date.month == 6:

                    if property_quoterly_share_pricing.quarter3_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter3_per_share_amount
                        data = {
                            "year": 'Q3\'' + str(purchase_year),
                            "final_value": final_value
                        }
                    last_quarter_price.append(data)

                    if property_quoterly_share_pricing.quarter4_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter4_per_share_amount
                        data = {
                            "year": 'Q4\'' + str(purchase_year),
                            "final_value": final_value
                        }
                    last_quarter_price.append(data)



                elif closing_date.month == 7 or closing_date.month == 8 or closing_date.month == 9:

                    if property_quoterly_share_pricing.quarter4_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter4_per_share_amount
                        data = {
                            "year": 'Q4\'' + str(purchase_year),
                            "final_value": final_value
                        }
                    last_quarter_price.append(data)


                elif closing_date.month == 10 or closing_date.month == 11 or closing_date.month == 12:

                    pass

            else:

                if closing_date.month == 1 or closing_date.month == 2 or closing_date.month == 3:
                    data = {
                        "year": 'Q2\'' + str(purchase_year),
                        "final_value": 0
                    }
                    last_quarter_price.append(data)

                    data = {
                        "year": 'Q3\'' + str(purchase_year),
                        "final_value": 0
                    }
                    last_quarter_price.append(data)

                    data = {
                        "year": 'Q4\'' + str(purchase_year),
                        "final_value": 0
                    }
                    last_quarter_price.append(data)

                elif closing_date.month == 4 or closing_date.month == 5 or closing_date.month == 6:

                    data = {
                        "year": 'Q3\'' + str(purchase_year),
                        "final_value": 0
                    }
                    last_quarter_price.append(data)

                    data = {
                        "year": 'Q4\'' + str(purchase_year),
                        "final_value": 0
                    }
                    last_quarter_price.append(data)

                elif closing_date.month == 7 or closing_date.month == 8 or closing_date.month == 9:

                    data = {
                        "year": 'Q4\'' + str(purchase_year),
                        "final_value": 0
                    }
                    last_quarter_price.append(data)

                elif closing_date.month == 10 or closing_date.month == 11 or closing_date.month == 12:
                    pass

            obj_propertyquaterlypricing = PropertyQuoterlySharePricing.objects.filter(
                property_id=obj_property).order_by('year')

            for item in obj_propertyquaterlypricing:

                if purchase_year < item.year:

                    property_quoterly_share_pricing = PropertyQuoterlySharePricing.objects.get(property_id=obj_property,
                                                                                               year=item.year)

                    if property_quoterly_share_pricing.quarter1_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter1_per_share_amount
                        data = {
                            "year": 'Q1\'' + str(item.year),
                            "final_value": final_value
                        }
                        last_quarter_price.append(data)

                    if property_quoterly_share_pricing.quarter2_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter2_per_share_amount
                        data = {
                            "year": 'Q2\'' + str(item.year),
                            "final_value": final_value
                        }
                        last_quarter_price.append(data)

                    if property_quoterly_share_pricing.quarter3_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter3_per_share_amount
                        data = {
                            "year": 'Q3\'' + str(item.year),
                            "final_value": final_value
                        }
                        last_quarter_price.append(data)

                    if property_quoterly_share_pricing.quarter4_per_share_amount != None:
                        final_value = property_quoterly_share_pricing.quarter4_per_share_amount
                        data = {
                            "year": 'Q4\'' + str(item.year),
                            "final_value": final_value
                        }
                        last_quarter_price.append(data)

            property_quoterly_share_pricingobj = PropertyQuoterlySharePricing.objects.filter(
                property_id=obj_property).exclude(year__lt=purchase_year)

            property_quoterly_share_pricingobj = property_quoterly_share_pricingobj.order_by('-year')

            obj_PropertyQuoterlySharePricing = PropertyQuoterlySharePricingSerializer(
                property_quoterly_share_pricingobj, many=True).data

            percentage = 0
            price = 0
            rental_price = 0
            roi_percentage = 0

            for item in property_quoterly_share_pricingobj:

                property_quoterly_share_pricing = PropertyQuoterlySharePricing.objects.get(property_id=obj_property,
                                                                                           year=item.year)

                if item.year == purchase_year:
                    if purchase_quoter == 'Q3':
                        if property_quoterly_share_pricing.quarter4_per_share_amount != 0:
                            percentage = ((
                                                      property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price) / purchase_price) * 100
                            price = property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price
                            break
                        else:
                            percentage = 0
                            price = 0
                            break
                    elif purchase_quoter == 'Q2':
                        if property_quoterly_share_pricing.quarter4_per_share_amount != 0:
                            percentage = ((
                                                      property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price) / purchase_price) * 100
                            price = property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price
                            break
                        elif property_quoterly_share_pricing.quarter3_per_share_amount != 0:
                            percentage = ((
                                                      property_quoterly_share_pricing.quarter3_per_share_amount - purchase_price) / purchase_price) * 100
                            price = property_quoterly_share_pricing.quarter3_per_share_amount - purchase_price
                            break
                        else:
                            percentage = 0
                            price = 0
                            break
                    elif purchase_quoter == 'Q1':
                        if property_quoterly_share_pricing.quarter4_per_share_amount != 0:
                            percentage = ((
                                                      property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price) / purchase_price) * 100
                            price = property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price
                            break
                        elif property_quoterly_share_pricing.quarter3_per_share_amount != 0:
                            percentage = ((
                                                      property_quoterly_share_pricing.quarter3_per_share_amount - purchase_price) / purchase_price) * 100
                            price = property_quoterly_share_pricing.quarter3_per_share_amount - purchase_price
                            break
                        elif property_quoterly_share_pricing.quarter2_per_share_amount != 0:
                            percentage = ((
                                                      property_quoterly_share_pricing.quarter2_per_share_amount - purchase_price) / purchase_price) * 100
                            price = property_quoterly_share_pricing.quarter2_per_share_amount - purchase_price
                            break
                        else:
                            percentage = 0
                            price = 0
                            break
                    else:
                        percentage = 0
                        price = 0
                        break

                else:
                    if property_quoterly_share_pricing.quarter4_per_share_amount != 0:
                        percentage = ((
                                                  property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price) / purchase_price) * 100
                        price = property_quoterly_share_pricing.quarter4_per_share_amount - purchase_price
                        break
                    elif property_quoterly_share_pricing.quarter3_per_share_amount != 0:
                        percentage = ((
                                                  property_quoterly_share_pricing.quarter3_per_share_amount - purchase_price) / purchase_price) * 100
                        price = property_quoterly_share_pricing.quarter3_per_share_amount - purchase_price
                        break
                    elif property_quoterly_share_pricing.quarter2_per_share_amount != 0:
                        percentage = ((
                                                  property_quoterly_share_pricing.quarter2_per_share_amount - purchase_price) / purchase_price) * 100
                        price = property_quoterly_share_pricing.quarter2_per_share_amount - purchase_price
                        break
                    elif property_quoterly_share_pricing.quarter1_per_share_amount != 0:
                        percentage = ((
                                                  property_quoterly_share_pricing.quarter1_per_share_amount - purchase_price) / purchase_price) * 100
                        price = property_quoterly_share_pricing.quarter1_per_share_amount - purchase_price
                        break
                    else:
                        pass

            if percentage < 0:
                percentage = 0

            if price < 0:
                price = 0

            roi_price = (
                                    price + rental_price - base_currency_property_pricing.monthly_subscription_fee) / purchase_price
            roi_percentage = (price / purchase_price) * 100

            if roi_price < 0:
                roi_price = 0

            if roi_percentage < 0:
                roi_percentage = 0

            all_data = {
                "appriciation_percentage": round(percentage, 2),
                "appriciation_price": price,
                "last_quarter_price": last_quarter_price,
                "roi_price": round(roi_price, 2),
                "roi_percentage": round(roi_percentage, 2),
                "purchase_price": purchase_price,
                "closing_date": closing_date,

            }

            return Response(util.success(self, all_data))

        except Exception as e:
            all_data = {
                "appriciation_percentage": None,
                "appriciation_price": None,
                "last_quarter_price": [],
                "roi_price": None,
                "roi_percentage": None,
                "error": str(e)
            }
            return Response(util.success(self, all_data))
