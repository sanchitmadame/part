import pytz
from django.utils.timezone import make_aware, utc
from rest_framework.views import APIView
from rest_framework.response import Response
from apps.master import util
from datetime import datetime
from django.core.cache import cache

class ClearRentalCacheData(APIView):
    def get(self, request):
        try:
            # 1. Clear the cache
            cache.clear()
            # 2. Set current timestamp as last clear time
            now = datetime.now()
            cache.set("last_reset_time", now.isoformat(), timeout=None)  # Persist until manually changed

            # 3. Get the timestamp and format
            last_clear_time = datetime.fromisoformat(cache.get("last_reset_time"))

            data = util.success(self, msg={})
            data['message'] = {
                "last_reset_time": last_clear_time.strftime("%d-%b-%Y %I:%M:%S %p"),
            }
            return Response(data)
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))

class ClearLandlordCacheData(APIView):
    def get(self, request):
        try:
            # 1. Clear the cache
            cache.clear()
            # 2. Set current timestamp as last clear time
            now = datetime.now()
            cache.set("last_reset_time", now.isoformat(), timeout=None)  # Persist until manually changed

            # 3. Get the timestamp and format
            last_clear_time = datetime.fromisoformat(cache.get("last_reset_time"))

            data = util.success(self, msg={})
            data['message'] = {
                "last_reset_time": last_clear_time.strftime("%d-%b-%Y %I:%M:%S %p"),
            }
            return Response(data)
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))

class CacheLastRestTime(APIView):
    def get(self, request):
        try:
            last_reset_time_str = cache.get("last_reset_time")
            if not last_reset_time_str:
                data = util.success(self, msg={})
                data['message'] = {
                    "last_reset_time": None,
                }
                return Response(data)
                # return Response(util.error(self, msg="No reset time found", errmsg="Cache key not set"))


            naive_dt = datetime.fromisoformat(last_reset_time_str)

            # Assume stored time is in UTC and make it timezone-aware
            utc_dt = make_aware(naive_dt, timezone=utc)

            # Convert to Africa/Cairo timezone
            cairo_tz = pytz.timezone('Africa/Cairo')
            cairo_time = utc_dt.astimezone(cairo_tz)

            # Format as human-readable string
            formatted_time = cairo_time.strftime("%d-%b-%Y %I:%M:%S %p")
            
            # Return formatted data
            data = util.success(self, msg={})
            data['message'] = {
                "last_reset_time": formatted_time,
            }
            return Response(data)

        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))