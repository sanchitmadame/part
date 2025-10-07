# views.py
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
import logging
from apps.booking_engine.models import *
from apps.booking_engine.utils.hostfully import Utils
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class HostfullyWebhookBookingStatus(APIView):
    def post(self,request):
        if request.method == "POST":
            try:
                payload = json.loads(request.body)
                event_type = payload.get("event_type")
                lead_uid = payload.get("lead_uid")
                print("payload",payload)
                print("event_type",event_type)
                print("lead_uid",lead_uid)
                if event_type == "BOOKING_CANCELLED":
                    # Handle new booking
                    handle_cancelled_booking(lead_uid)
                elif event_type == "BOOKING_UPDATED":
                    # Handle booking update
                    handle_updated_booking(lead_uid)
                return JsonResponse({"status": "ok"}, status=200)
            except Exception as e:
                logger.error(f"Webhook processing error: {e}")
                return JsonResponse({"error": "Server error"}, status=500)

        return JsonResponse({"error": "Invalid request"}, status=400)



def handle_updated_booking(lead_uid):
    # Update booking in DB
    try:
        booking_obj = BookingMaster.objects.get(pms_lead_uid=str(lead_uid))
        booking_obj.pms_booking_status = "BOOKED"
        booking_obj.pms_booking_type = "BOOKING"
        booking_obj.save()
    except Exception as e:
        print("Something went wrong",e)

def handle_cancelled_booking(lead_uid):
    # Update booking in DB
    try:
        booking_obj = BookingMaster.objects.get(pms_lead_uid=str(lead_uid))
        booking_obj.pms_booking_status = "CANCELLED"
        booking_obj.pms_booking_type = "BOOKING"
        booking_obj.save()
    except Exception as e:
        print("Something went wrong",e)
