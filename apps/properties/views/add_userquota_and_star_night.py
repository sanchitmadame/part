from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import QuotaManagement, HolidayPlan
from apps.master import util
from apps.properties.models import Property, PropertyPurchaseLead, UserQuota, PropertyShare, PropertyHolidayRule
from apps.properties.serializers import PropertyCoOwnerSerializers


class UserQuotaAndStarNightView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            year = request.GET.get('year')
            property_id = request.GET.get('property_id')
            if year and property_id:
                try:
                    obj_property = Property.objects.get(id=property_id)
                except Property.DoesNotExist:
                    return Response(util.error(self, "Property not found."))

                is_button_disable = True
                property_purchase_leads = PropertyPurchaseLead.objects.filter(
                    property_id=obj_property, purchase_status=2, is_active_co_owner=True
                )

                for purchase_lead in property_purchase_leads:
                    if not UserQuota.objects.filter(
                            property_id=purchase_lead.property_id.id,
                            propertypurchaselead_id=purchase_lead.id,
                            user_auth_id=purchase_lead.user_auth_id.id,
                            year=year
                    ).exists():
                        is_button_disable = False

                return Response(util.success(self, is_button_disable))
            else:
                return Response(util.error(self, "Invalid data."))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def post(self, request, format=None):
        try:
            data = request.data
            property_id = data.get('property_id')
            year = data.get('year')

            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property not found"))

            try:
                obj_property_share = PropertyShare.objects.get(property_id=obj_property)
            except PropertyShare.DoesNotExist:
                return Response(util.error(self, "Property Share not found"))

            property_purchase_leads = PropertyPurchaseLead.objects.filter(
                property_id=obj_property, purchase_status=2, is_active_co_owner=True
            )

            for purchase_lead in property_purchase_leads:
                if not UserQuota.objects.filter(
                        property_id=purchase_lead.property_id.id,
                        propertypurchaselead_id=purchase_lead.id,
                        user_auth_id=purchase_lead.user_auth_id.id,
                        year=year
                ).exists():
                    booking_rule = purchase_lead.booking_rules
                    if booking_rule is None:
                        return Response(util.error(
                            self, f"add booking rule for that {purchase_lead.user_auth_id.email} user for that property")
                        )

                    obj_quota_management = QuotaManagement.objects.filter(
                        bookingrule_id=booking_rule, sharepattern=obj_property_share.total_share, month=13
                    )

                    if not obj_quota_management.exists():
                        return Response(util.error(self, f"Quota not manage for that property"))

                    for item in obj_quota_management:
                        UserQuota.objects.create(
                            propertypurchaselead_id=purchase_lead,
                            property_id=purchase_lead.property_id,
                            user_auth_id=purchase_lead.user_auth_id,
                            year=year,
                            season_id=item.season,
                            total_allocated_nights=item.night * int(purchase_lead.number_of_shares_approved),
                            total_allocated_stays=item.stay * int(purchase_lead.number_of_shares_approved),
                            available_nights=item.night * int(purchase_lead.number_of_shares_approved),
                            available_stays=item.stay * int(purchase_lead.number_of_shares_approved)
                        )

                    property_holiday = PropertyHolidayRule.objects.get(property_id=purchase_lead.property_id)
                    property_holiday_property_city = property_holiday.city_id
                    property_star_night_holiday_plan = HolidayPlan.objects.filter(
                        city_id=property_holiday_property_city, is_start_night=True
                    )
                    purchase_lead.allocated_star_nights_ids.clear()
                    purchase_lead.allocated_star_nights_ids.add(*property_star_night_holiday_plan)
                    purchase_lead.save()

            return Response(util.success(self, "User quota added successfully"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class GetAllPropertyForUserQuotaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            obj_property = Property.objects.all()
            serializers_property = PropertyCoOwnerSerializers(obj_property, many=True).data
            return Response(util.success(self, serializers_property))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class AddStarNightsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            property_id = request.GET.get('property_id')

            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property not found"))

            property_purchase_leads = PropertyPurchaseLead.objects.filter(
                property_id=obj_property, purchase_status=2, is_active_co_owner=True
            )

            for purchase_lead in property_purchase_leads:
                property_holiday = PropertyHolidayRule.objects.get(property_id=purchase_lead.property_id)
                property_holiday_property_city = property_holiday.city_id
                property_star_night_holiday_plan = HolidayPlan.objects.filter(
                    city_id=property_holiday_property_city, is_start_night=True
                )
                purchase_lead.allocated_star_nights_ids.clear()
                purchase_lead.allocated_star_nights_ids.add(*property_star_night_holiday_plan)
                purchase_lead.save()

            return Response(util.success(self, "Star Night added successfully"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))