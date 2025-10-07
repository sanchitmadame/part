from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.referral.serializers import CouponSerializer
from apps.referral.models import ReffralUserType, ReffralCouponType, Campaign, Coupon, ReffralMaster


class CampaignCouponView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            referral_master_id = request.query_params.get('referral_master_id')
            compaign_id = request.query_params.get('compaign_id')

            data = request.data
            i_reffralusertype_id = data.get('reffralusertype_id')
            i_reffralcoupontype_id = data.get('reffralcoupontype_id')
            s_coupon_name = data.get('coupon_name')
            s_coupon_code = data.get('coupon_code')
            s_coupon_type = data.get('coupon_type')
            i_coupon_value = data.get('coupon_value')
            i_usages_per_user = data.get('usages_per_user')
            d_start_date = data.get('start_date')
            d_end_date = data.get('end_date')
            b_is_standard_referral_flow_coupon = data.get('is_standard_referral_flow_coupon')

            if not ReffralUserType.objects.filter(id=i_reffralusertype_id).exists():
                return Response(util.error(self, "reffral user type id does not exist"))

            if not ReffralCouponType.objects.filter(id=i_reffralcoupontype_id).exists():
                return Response(util.error(self, "reffral coupon type id does not exist"))

            obj_reffralusertype = ReffralUserType.objects.get(id=i_reffralusertype_id)
            obj_reffralcoupontype = ReffralCouponType.objects.get(id=i_reffralcoupontype_id)

            if "Adhoc" in obj_reffralcoupontype.title or "adhoc" in obj_reffralcoupontype.title:
                i_invoice_choices = 2
            elif "subscription" in obj_reffralcoupontype.title or "Subscription" in obj_reffralcoupontype.title:
                i_invoice_choices = 1
            else:
                i_invoice_choices = 3

            obj_compaign = None

            if compaign_id is not None:
                obj_compaign = Campaign.objects.get(id=compaign_id)

                if Coupon.objects.filter(
                        reffral_Master=obj_compaign.reffralmaster_id,
                        is_standard_referral_flow_coupon=b_is_standard_referral_flow_coupon,
                        reffral_user_type=obj_reffralusertype, reffral_coupon_type=obj_reffralcoupontype
                ).exists():
                    return Response(util.error(self, " Coupon for user type and coupon type already exists."))
                else:
                    if Coupon.objects.filter(
                            reffral_Master=obj_compaign.reffralmaster_id, campaign=obj_compaign,
                            is_standard_referral_flow_coupon=b_is_standard_referral_flow_coupon,
                            reffral_user_type=obj_reffralusertype, reffral_coupon_type=obj_reffralcoupontype
                    ).exists():
                        return Response(util.error(self, " user type and coupon type already exists for that compaign"))

                Coupon.objects.create(
                    campaign=obj_compaign,
                    reffral_Master=obj_compaign.reffralmaster_id,
                    reffral_user_type=obj_reffralusertype,
                    reffral_coupon_type=obj_reffralcoupontype,
                    name=s_coupon_name,
                    code=s_coupon_code,
                    ctype=s_coupon_type,
                    value=i_coupon_value,
                    usages_per_user=i_usages_per_user,
                    start_date=d_start_date,
                    end_date=d_end_date,
                    invoice_choices=i_invoice_choices,
                    total_usage=0,
                    is_standard_referral_flow_coupon=b_is_standard_referral_flow_coupon
                )

                return Response(util.success(self, "Campaign Coupon Created Success"))

            elif referral_master_id is not None:
                reffralmasterobj = ReffralMaster.objects.get(id=referral_master_id)

                if Coupon.objects.filter(
                        reffral_Master=reffralmasterobj, campaign=obj_compaign,
                        is_standard_referral_flow_coupon=b_is_standard_referral_flow_coupon,
                        reffral_user_type=obj_reffralusertype,
                        reffral_coupon_type=obj_reffralcoupontype
                ).exists():
                    return Response(util.error(self, " Coupon for user type and coupon type already exists."))

                Coupon.objects.create(
                    reffral_Master=reffralmasterobj,
                    reffral_user_type=obj_reffralusertype,
                    reffral_coupon_type=obj_reffralcoupontype,
                    name=s_coupon_name,
                    code=s_coupon_code,
                    ctype=s_coupon_type,
                    value=i_coupon_value,
                    usages_per_user=i_usages_per_user,
                    start_date=d_start_date,
                    end_date=d_end_date,
                    invoice_choices=i_invoice_choices,
                    total_usage=0,
                    is_standard_referral_flow_coupon=b_is_standard_referral_flow_coupon
                )

                return Response(util.success(self, "Standard Coupon Created Success"))

            else:
                return Response(util.error(self, "Invalid request. Provide compaign_id or referral_master_id."), status=400)

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def get(self, request):
        try:
            referral_master_id = request.query_params.get('referral_master_id')
            coupon_id = request.query_params.get('coupon_id')
            compaign_id = request.query_params.get('compaign_id')

            if compaign_id is not None:
                obj_compaign = Campaign.objects.get(id=compaign_id)
                obj_coupon = Coupon.objects.filter(campaign=obj_compaign)
                serializers_coupon = CouponSerializer(obj_coupon, many=True).data
                return Response(util.success(self, serializers_coupon))
            elif coupon_id is not None:
                obj_coupon = Coupon.objects.get(id=coupon_id)
                serializers_coupon = CouponSerializer(obj_coupon).data
                return Response(util.success(self, serializers_coupon))
            elif referral_master_id is not None:
                obj_referral_master = ReffralMaster.objects.get(id=referral_master_id)
                if obj_referral_master.is_campaign is False:
                    obj_coupon = Coupon.objects.filter(reffral_Master=obj_referral_master)
                    serializers_coupon = CouponSerializer(obj_coupon, many=True).data
                    return Response(util.success(self, serializers_coupon))
                else:
                    return Response(util.success(self, f'{obj_referral_master.is_campaign=}'))
            else:
                return Response(util.error(self, ('Invalid data')), status=400)

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            coupon_id = request.query_params.get('coupon_id')
            if coupon_id is None:
                raise Exception('Required query-param: coupon_id.')

            data = request.data

            i_coupon_value = data.get('coupon_value')
            d_start_date = data.get('start_date')
            d_end_date = data.get('end_date')

            obj_coupon = Coupon.objects.get(id=coupon_id)

            if i_coupon_value is not None:
                obj_coupon.value = i_coupon_value

            if d_start_date is not None:
                obj_coupon.start_date = d_start_date

            if d_end_date is not None:
                obj_coupon.end_date = d_end_date

            obj_coupon.save()
            return Response(util.success(self, "updated successfully"))

        except Coupon.DoesNotExist:
            return Response(util.error(self, 'Coupon does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def delete(self, request):
        try:
            coupon_id = request.query_params.get('coupon_id')
            if coupon_id is None:
                raise Exception('Required query-param: coupon_id.')

            Coupon.objects.get(id=coupon_id).delete()
            return Response(util.success(self, " coupon deleted successfully"))

        except Coupon.DoesNotExist:
            return Response(util.error(self, 'Coupon does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
