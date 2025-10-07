from datetime import datetime

from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking
from apps.booking.models import Season, HolidayPlan
from apps.booking.serializers import HolidayPlanSerializers
from apps.master import util
from apps.master.models import City
from apps.properties.models import PropertyHolidayRule, PropertyPurchaseLead


class HolidayPlanView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        # try:
        data = request.data
        i_city_id = data.get('city_id')
        i_property_season_id = data.get('property_season_id')
        i_holiday_plan_name = data.get('holiday_plan_name', None)
        d_holiday_start_date = data.get('holiday_start_date')
        d_holiday_end_date = data.get('holiday_end_date')
        b_is_star_night = data.get('is_star_night')
        b_is_holiday = data.get('is_holiday')
        s_holiday_name = data.get('holiday_name', None)

        obj_city = City.objects.get(slug=i_city_id)

        if i_property_season_id is not None:
            obj_season = Season.objects.get(id=i_property_season_id)
        else:
            obj_season = None

        existing_holiday_plans = HolidayPlan.objects.filter(
            Q(city_id=obj_city.id),
            Q(holiday_start_date__lt=d_holiday_end_date),
            Q(holiday_end_date__gt=d_holiday_start_date),
            Q(property_season_id__isnull=False)
        )

        if obj_season is not None and not existing_holiday_plans.exists() and not b_is_star_night and not b_is_holiday:
            obj_holidayplan = HolidayPlan.objects.create(
                city_id=obj_city,
                property_season_id=obj_season,
                holiday_plan_name=i_holiday_plan_name,
                holiday_start_date=d_holiday_start_date,
                holiday_end_date=d_holiday_end_date,
                is_start_night=False,
                is_holiday=False,
            )

            if PropertyHolidayRule.objects.filter(city_id=obj_city).exists():
                obj_holidayplan.is_editable = False
            else:
                obj_holidayplan.is_editable = True

            obj_holidayplan.save()
            return Response(util.success(self, "Holiday rules saved"))

        elif obj_season is None and b_is_star_night:
            obj_holidayplan = HolidayPlan.objects.create(
                city_id=obj_city,
                property_season_id=None,
                holiday_plan_name=i_holiday_plan_name,
                holiday_start_date=d_holiday_start_date,
                holiday_end_date=d_holiday_end_date,
                is_start_night=b_is_star_night,
                is_holiday=False,
            )

            obj_propertyholiday = PropertyHolidayRule.objects.filter(city_id=obj_holidayplan.city_id)

            for obj_holiday in obj_propertyholiday:

                obj_propertypurchaseleads = PropertyPurchaseLead.objects.filter(
                    property_id=obj_holiday.property_id, purchase_status=2, is_active_co_owner=True
                )

                for purchaselead in obj_propertypurchaseleads:
                    purchaselead.allocated_star_nights_ids.add(obj_holidayplan)
                    purchaselead.save()

            if PropertyHolidayRule.objects.filter(city_id=obj_city).exists():
                obj_holidayplan.is_editable = False
            else:
                obj_holidayplan.is_editable = True

            obj_holidayplan.save()
            return Response(util.success(self, "Holiday rules saved"))

        elif obj_season is None and b_is_holiday:
            obj_holidayplan = HolidayPlan.objects.create(
                city_id=obj_city,
                property_season_id=None,
                holiday_plan_name=i_holiday_plan_name,
                holiday_start_date=d_holiday_start_date,
                holiday_end_date=d_holiday_end_date,
                is_start_night=False,
                is_holiday=b_is_holiday,
                holiday_name=s_holiday_name,
            )

            if PropertyHolidayRule.objects.filter(city_id=obj_city).exists():
                obj_holidayplan.is_editable = False
            else:
                obj_holidayplan.is_editable = True

            obj_holidayplan.save()
            return Response(util.success(self, "Holiday rules saved"))
        else:
            return Response(util.error(self, "Holiday rules already exists!"))

    # except:
    #     return Response(util.error(self, "Something went wrong!"))

    def put(self, request, format=None):
        try:
            holidayplan_id = request.GET.get('holidayplan_id')
            if holidayplan_id:
                data = request.data
                i_city_id = data.get('city_id')
                i_property_season_id = data.get('property_season_id')
                i_holiday_plan_name = data.get('holiday_plan_name')
                d_holiday_start_date = data.get('holiday_start_date')
                d_holiday_end_date = data.get('holiday_end_date')
                b_is_start_night = data.get('is_start_night')
                b_is_holiday = data.get('is_holiday')
                s_holiday_name = data.get('holiday_name', None)

                obj_holidayplan = HolidayPlan.objects.get(id=holidayplan_id)

                if i_property_season_id != None:
                    obj_season = Season.objects.get(id=i_property_season_id)
                    obj_holidayplan.property_season_id = obj_season

                if i_city_id != None:
                    obj_city = City.objects.get(id=i_city_id)
                    obj_holidayplan.city_id = obj_city

                if i_holiday_plan_name != None:
                    obj_holidayplan.holiday_plan_name = i_holiday_plan_name

                if d_holiday_start_date != None:
                    obj_holidayplan.holiday_start_date = d_holiday_start_date

                if d_holiday_end_date != None:
                    obj_holidayplan.holiday_end_date = d_holiday_end_date

                if b_is_start_night != None:
                    obj_holidayplan.is_start_night = b_is_start_night

                if b_is_holiday != None:
                    obj_holidayplan.is_holiday = b_is_holiday

                if s_holiday_name != None:
                    obj_holidayplan.holiday_name = s_holiday_name

                obj_holidayplan.save()

                return Response(util.success(self, 'Property Holiday Plan updated successfully'))
            else:
                return Response(util.error(self, 'ID parameter is missing'))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def get(self, request, format=None):
        try:
            holidayplan_id = request.GET.get('holidayplan_id')

            city_id = request.GET.get('city_id')
            target_year = request.GET.get('year')

            if city_id:
                obj_city = City.objects.get(slug=city_id)
                obj_holidayplan = HolidayPlan.objects.filter(city_id=obj_city).filter(
                    holiday_start_date__year=target_year, holiday_end_date__year=target_year)

                if PropertyHolidayRule.objects.filter(city_id=obj_city).exists():
                    obj_holidayplan.update(is_editable=False)
                else:
                    obj_holidayplan.update(is_editable=True)

                serializer_holidayplan = HolidayPlanSerializers(obj_holidayplan, many=True).data
                return Response(util.success(self, serializer_holidayplan))
            elif holidayplan_id:
                obj_holidayplan = HolidayPlan.objects.get(id=holidayplan_id)
                serializer_holidayplan = HolidayPlanSerializers(obj_holidayplan).data
                return Response(util.success(self, serializer_holidayplan))

            else:
                obj_holidayplan = HolidayPlan.objects.all()
                serializer_holidayplan = HolidayPlanSerializers(obj_holidayplan, many=True).data
                return Response(util.success(self, serializer_holidayplan))

        except Exception as e:
            return Response(util.error(self, str(e)))

    def delete(self, request, format=None):
        try:
            holidayplan_id = request.GET.get('holidayplan_id')

            try:
                obj_holidayplan = HolidayPlan.objects.get(id=holidayplan_id)
                if obj_holidayplan.is_start_night == True:

                    obj_propertyholiday = PropertyHolidayRule.objects.filter(city_id=obj_holidayplan.city_id)

                    for obj_holiday in obj_propertyholiday:

                        obj_propertypurchaseleads = PropertyPurchaseLead.objects.filter(
                            property_id=obj_holiday.property_id, purchase_status=2, is_active_co_owner=True
                        )

                        for purchaselead in obj_propertypurchaseleads:
                            purchaselead.allocated_star_nights_ids.remove(obj_holidayplan)
                            purchaselead.save()

                    obj_holidayplan.delete()
                    return Response(util.success(self, "Holiday plan deleted successfully"))

            except HolidayPlan.DoesNotExist:
                return Response(util.error(self, "Holiday plan not found."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class UpdateStarnightHolidayView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, format=None):
        try:
            holidayplan_id = request.GET.get('holidayplan_id')
            obj_holidayplan = HolidayPlan.objects.get(id=holidayplan_id)

            if obj_holidayplan.is_start_night or obj_holidayplan.is_holiday:
                data = request.data
                d_holiday_start_date = data.get('holiday_start_date')
                d_holiday_end_date = data.get('holiday_end_date')

                if d_holiday_start_date != None:
                    obj_holidayplan.holiday_start_date = d_holiday_start_date

                if d_holiday_end_date != None:
                    obj_holidayplan.holiday_end_date = d_holiday_end_date

                obj_holidayplan.save()

                return Response(util.success(self, "Day update "))

            elif obj_holidayplan.property_season_id:
                data = request.data
                i_property_season_id = data.get('property_season_id')

                if i_property_season_id != None:
                    obj_season = Season.objects.get(id=i_property_season_id)
                    obj_holidayplan.property_season_id = obj_season

                obj_holidayplan.save()
                return Response(util.success(self, "update season "))

            else:
                return Response(util.error(self, "Enter holiday rule id"))
        except Exception as e:
            return Response(util.error(self, str(e)))

# class StarNightView(APIView):
#     permission_classes = [IsAuthenticated]

#     def put(self, request, format = None):
#         try:
#             holidayplan_id = request.GET.get('holidayplan_id')
#             if holidayplan_id :
# obj_holidayrule = HolidayPlan.objects.get(id = holidayplan_id)
#                 data = request.data
#                 d_holiday_start_date = data.get('holiday_start_date')
#                 d_holiday_end_date = data.get('holiday_end_date')

#                 if d_holiday_start_date != None :
#                     obj_holidayrule.holiday_start_date = d_holiday_start_date

#                 if d_holiday_end_date != None :
#                     obj_holidayrule.holiday_end_date = d_holiday_end_date

#                 obj_holidayrule.save()

#                 return Response (util.success(self,"Star Night Update"))
#             else:
#                 return Response (util.error(self,"Enter holiday rule id"))

#         except Exception as e:
#             return Response(util.error(self, "Something went wrong!"))


class HolidayAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def post(self ,request):
        try:

            holidayplan_id = request.GET.get('holidayplan_id')
            if holidayplan_id :
                obj_holidayplan = HolidayPlan.objects.get(id =holidayplan_id)
                data = request.data
                holiday_start_day = data.get('holiday_start_date')
                holiday_end_date = data.get('holiday_end_date')

                if holiday_start_day and holiday_end_date:

                    property_holiday_rule = PropertyHolidayRule.objects.filter(city_id=obj_holidayplan.city_id)
                    property_ids = property_holiday_rule.values_list('property_id', flat=True)

                    start_date_year = obj_holidayplan.holiday_start_date.year

                    bookings = Booking.objects.filter(
                        property_id__in=property_ids,
                        start_date__year=start_date_year
                    ).exclude(booking_status__in=[0, 4])

                    for booking in bookings:
                        booking_start_date = booking.start_date.date()
                        booking_end_date = booking.end_date.date()
                        start_date = obj_holidayplan.holiday_start_date
                        end_date = obj_holidayplan.holiday_end_date

                        if (start_date <= booking_start_date and booking_end_date <= end_date) or (start_date > booking_start_date and booking_end_date > end_date) or ( booking_start_date < start_date <= booking_end_date) or (booking_start_date <= end_date < booking_end_date) :
                            return Response(
                                util.error(self, "We found couple of booking in this season, You can't update the holiday rules on this selection"))


                    if holiday_start_day:
                        obj_holidayplan.holiday_start_date = holiday_start_day

                    if holiday_end_date:
                        obj_holidayplan.holiday_end_date = holiday_end_date

                    obj_holidayplan.save()
                    return Response(util.success(self, 'Holiday updated successfully.'))
            else:
                return Response(util.error(self , "Holiday plan ID required."))
        except Exception as e:
            return Response(util.error(self, str(e)))
