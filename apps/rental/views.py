import datetime

from django.conf import settings
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
import json
from apps.booking_engine.models import BookingMaster, TransactionMaster ,PropertyModel,PropertyAddress,Gift
from apps.booking_engine.serializers import BookingMasterSerializer, GiftSerializer
from apps.booking_engine.services import PropertyService
from apps.booking_engine.utils.hostfully import Utils
from apps.master import util
from apps.payment_gateway.paymob_requests import get_payment_token
from apps.payment_gateway.paymob_pixel_requests import get_pixel_secret_key
from apps.referral.models import Coupon
from apps.rental.hero_sec_data import get_random_data
from django.contrib.auth import get_user_model

from apps.rental.models import ContactUsRentalDetails,ErrorLogModel
from apps.rental.serializers import ContactUsDetailsSerializer
from apps.users.notification import EmailNotification


from django.core.mail import EmailMultiAlternatives
from django.template.loader import get_template

User = get_user_model()


class PropertiesAPIView(APIView):

    # permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            "Commented Code of Getting all properties from hostfully api "
            # properties = PropertyService.get_properties(for_date=datetime.date.today())
            # data = util.success(self, msg={})
            # data['message'] = {
            #     "properties": properties,
            #     "count": len(properties)
            # }
            # return Response(data)
            "Given Code of getting all properties from database which we store in database using celery"
            properties = PropertyService.get_property_list()
            data = util.success(self, msg={})
            data['message'] = {
                "properties": properties,
                "count": len(properties)
            }
            return Response(data)

        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))


class PropertiesSearchAPIView(APIView):

    permission_classes = [AllowAny]

    def get(self, request):
        try:
            location = request.query_params.get('location', None)
            checkin = request.query_params.get('checkin', None)
            checkout = request.query_params.get('checkout', None)
            guests = request.query_params.get('guests', None)
            guests = 1 if not guests else int(guests)
            sort = request.query_params.get('sort', None)
            properties = PropertyService.get_filtered_properties(location=location, checkin=checkin, checkout=checkout, guests=guests)
            data = util.success(self, msg={})
            if sort =="low-high":
                properties = sorted(properties, key=lambda x: x.get('daily_rate', 0))
            elif sort=="high-low":
                properties = sorted(properties, key=lambda x: x.get('daily_rate', 0), reverse=True)
            else:
                properties= properties
            data['message'] = {
                "properties": properties,
                "count": len(properties)
            }
            return Response(data)
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))


class PropertiesDetailsAPIView(APIView):

    # permission_classes = [IsAuthenticated]

    def get(self, request, property_uid):
        try:
            "Commented code of geting details of property from hostfully"
            # properties = PropertyService.get_property_details(
            #     property_uid=property_uid, for_date=datetime.date.today().strftime('%Y-%m-%d')
            # )
            "given code of geting details of property from local database"
            properties = PropertyService.get_local_property_details(
                property_uid=property_uid, for_date=datetime.date.today().strftime('%Y-%m-%d')
            )
            if any(properties):
                return Response(util.success(self, msg=properties))
            else:
                d = util.error(self, msg='Record not found', errmsg='Record not found')
                d['code'] = 404
                return Response(d, status=404)
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))


class PropertyCalendarAPIView(APIView):

    # permission_classes = [IsAuthenticated]

    def get(self, request, property_uid):
        try:
            fd = request.query_params.get('from')
            td = request.query_params.get('to')
            if not (fd and td):
                raise Exception('from and to query-params required.')

            data = PropertyService.get_booked_dates(property_uid=property_uid, from_date=fd, to_date=td)
            data = {
                'property_uid': property_uid,'from': fd, 'to': td, 'booking_count': len(data), 'booked_dates': data,
            }
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))


class BookingHistoryAPIView(APIView):

    def get(self, request, email):
        try:
            today = request.query_params['today']
            datetime.datetime.strptime(today, '%Y-%m-%d')

            bm = BookingMaster.objects.filter(created_by=email)
            if bm:
                cb = list(set(bm.values_list('created_by', flat=True)))
                guest_emails = list({i for i in bm.values_list('guest_info__email', flat=True) if i})
                guest_emails.extend(cb)
            else:
                guest_emails = []

            data = PropertyService.get_booking_history(today=today, email=email, guest_emails=guest_emails)
            data = {
                'today': today, 'email': email, 'count': len(data), 'bookings': data,
            }
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))


class BookingRequestAPIView(APIView):

    def get(self, request):
        try:
            created_by = request.query_params.get('created_by')
            if not created_by:
                raise Exception('created_by query-param required.')
            queryset = BookingMaster.objects.filter(created_by=created_by)
            data = BookingMasterSerializer(queryset, many=True).data
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))

    def post(self, request):
        try:
            req_data = request.data
            # print(req_data,"req_data")
            checkin_date = datetime.datetime.strptime(req_data.get('checkin_date'), '%Y-%m-%d')
            checkout_date = datetime.datetime.strptime(req_data.get('checkout_date'), '%Y-%m-%d')

            f = PropertyService.is_available(property_uid=req_data.get('property_uid'), from_date=checkin_date, to_date=checkout_date)

            if not f:
                return Response(util.error(self, 'These dates are not available.', 'These dates are not available'))

            estimation_data = PropertyService.get_estimation(
                property_uid=req_data.get('property_uid'),
                guests=req_data.get('guests'),
                checkin_date=req_data.get('checkin_date'),
                checkout_date=req_data.get('checkout_date'),
                coupon_code=req_data.get('coupon_code'),
            )
            
            status_code, msg, obj = PropertyService.create_booking_request(req_data, estimation_data)

            if status_code == 200:
                booking_data = create_booking_master_dict_data(obj, req_data, estimation_data)
                serializer = BookingMasterSerializer(data=booking_data)
                
                if serializer.is_valid():
                    booking_master = serializer.save(gift_selection=req_data.get('wantsGift'))
                    billing_data = serializer.data['guest_info']
                    billing_data.update({
                        'street': 'na', 'building': 'na', 'floor': 'na', 'apartment': 'na', 'city': 'na',
                    })
                    
                    if req_data.get('wantsGift') == True:
                        try:
                            property_address = PropertyAddress.objects.get(property_uid__property_uid=req_data.get('property_uid'))
                            notifyuser = Gift.objects.get(city=property_address.city)
                            emails = json.loads(notifyuser.notify_to)
                            to = emails
                            html_template = get_template('email_templates/cap_gift_email.html')
                            text_template = get_template('email_templates/booking_req.txt')
                            subject = "you have opt in for free cap"
                            from_email = 'Partment <' + str(settings.DEFAULT_FROM_EMAIL) + ">"
                            context = {
                                'username': req_data['email'],
                                'propert_name':property_address.property_uid.property_name,
                                'check_in':req_data['checkin_date'],
                            }
                            text_content = text_template.render(context)
                            html_content = html_template.render(context)

                            msg = EmailMultiAlternatives(subject, text_content, from_email, to)
                            msg.attach_alternative(html_content, "text/html")
                            msg.send()
                            print(msg.send())
                        except:
                            pass
                    try:
                        if req_data.get('payment_mode') == "iframe":
                            payment_token, payment_gateway_order_id = get_payment_token(
                                total_amount=booking_master.gross_total,
                                currency=booking_master.currency,
                                billing_data=serializer.data['guest_info']
                            )

                        elif req_data.get('payment_mode') == "pixel":
                            payment_token, payment_gateway_order_id = get_pixel_secret_key(
                                total_amount=booking_master.gross_total,
                                currency=booking_master.currency,
                                billing_data=serializer.data['guest_info']
                            )

                        else:
                            raise Exception(f"Invalid payment mode: {req_data.get('payment_mode')}")
                        
                        _ = TransactionMaster.objects.create(
                            status='new', booking=booking_master, payment_gateway_order_id=payment_gateway_order_id
                        )

                    except Exception as e:
                        booking_master.transactions.all().delete()
                        booking_master.delete()
                        status_code, msg = PropertyService.delete_booking_request(lead_uid=obj['lead']['uid'])
                        raise Exception(f'Error in transaction-process: {e}')

                    resp = {'payment_token': payment_token}

                    return Response(util.success(self, resp))
                else:
                    return Response(util.error(self, msg='Something went wrong', errmsg=serializer.errors))
            else:
                return Response(util.error(self, msg='Something went wrong', errmsg=msg))
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))


class TransactionRequestAPIView(APIView):

    # permission_classes = [IsAuthenticated]
    def post(self, request):
        try:
            status_code = 400
            email_notification = EmailNotification()
            d = {
                'property_uid': '',
                'property_image': '',
                'property_name': '',
                'address': '',
                'city': '',
                'state': '',
                'country': '',
                'lat': None,
                'lng': None,
                'beds': 0,
                'bedrooms': 0,
                'bathrooms': 0,
                'guests': 0,
                'reviews_count': 0,
                'overall_reviews': 0,

                'checkin_date': '',
                'checkout_date': '',
                'transaction_date': '',
                'payment_method': '',
                'sub_total': '',
                'gross_total': '',
                'tax': '',
                'cleaning_fee': '',
                'lead_uid': '',
                'lead_status': '',
                'lead_type': '',
                'transaction_status': 'failed',
                'booking_status': 'failed',
                'pms_error_msg': '',
                'pms_status_code': 400
            }

            q_data = {i: request.query_params[i] for i in request.query_params}

            transaction_master, msg = TransactionMaster.update_transaction(**q_data)

            if msg == 'success':
                booking = transaction_master.booking
                prop_data = {}

                if booking:
                    prop_data = PropertyService.get_property(property_uid=booking.pms_property_uid)
                    prop_data['name'] = Utils.get_property_public_name(property_uid=booking.pms_property_uid)

                email_data = {
                    'username': f'{transaction_master.booking.guest_info.first_name}',
                    'property': prop_data.get('name', None),
                    'booking_id': transaction_master.booking.pms_lead_uid,
                    'check_in': transaction_master.booking.checkin_date,
                    'check_out': transaction_master.booking.checkout_date,
                    'amount': transaction_master.amount,
                    'currency': transaction_master.currency,
                }

                if email_data['check_in']:
                    email_data['check_in'] = f"{email_data['check_in'].strftime('%d-%m-%Y')} after 12:00:00 pm"

                if email_data['check_out']:
                    email_data['check_out'] = f"{email_data['check_out'].strftime('%d-%m-%Y')} before12:00:00 pm"

                d.update({
                    'transaction_date': transaction_master.transaction_time,
                    'payment_method': transaction_master.payment_method,
                })

                if booking:
                    d.update({
                        'sub_total': booking.sub_total,
                        'gross_total': booking.gross_total,
                        'tax': booking.tax_fee,
                        'cleaning_fee': booking.cleaning_fee,
                        'checkin_date': transaction_master.booking.checkin_date,
                        'checkout_date': transaction_master.booking.checkout_date,
                        'guests': transaction_master.booking.number_of_guests
                    })

                if prop_data:
                    d.update({
                        'property_uid': prop_data['uid'], 'property_name':  prop_data['name'],
                        'property_image': prop_data.get('pictureLink', ''),
                        'address': f"{prop_data['address']['address']} {prop_data['address']['address2']}",
                        'city': prop_data['address']['city'],
                        'state': prop_data['address']['state'],
                        'country': prop_data['address']['countryCode'],
                        'lat': prop_data['address']['latitude'],
                        'lng': prop_data['address']['longitude'],
                        'beds': prop_data['beds'],
                        'bedrooms': prop_data['bedrooms'],
                        'bathrooms': prop_data['bathrooms'],
                        'overall_reviews': prop_data['overall_reviews'],
                        'reviews_count': prop_data['reviews_count'],
                    })

                    # update transaction-status success/failed
                    d['transaction_status'] = transaction_master.status

                    # if payment transaction success
                    if d['transaction_status'] == 'success':
                        status_code = 200
                        pms_status_code, msg, lead_obj = PropertyService.mark_lead_as_booked(lead_uid=booking.pms_lead_uid)
                        pms_status_code, msg, order_obj = PropertyService.get_orders_by_lead(lead_uid=booking.pms_lead_uid)
                        # print(order_obj,"order_obj")
                        q_data['order_id'] = order_obj[0].get('uid')
                        pms_status_code, msg, transactions_obj = PropertyService.create_success_transaction(data=q_data)
                        if pms_status_code == 400:
                            ErrorLogModel.objects.create(error_message=msg,source="Hostfully")
                        if lead_obj:
                            lead_obj = lead_obj['lead']

                            d.update({
                                'lead_uid': lead_obj['uid'],
                                'lead_status': lead_obj['status'],
                                'lead_type': lead_obj['type'],
                                'booking_status': 'success',
                                'pms_error_msg': None,
                                'pms_status_code': 200
                            })
                            booking_obj = BookingMaster.objects.get(pms_lead_uid=booking.pms_lead_uid)
                            booking_obj.pms_booking_status="BOOKED"
                            booking_obj.pms_booking_type = "BOOKING"
                            booking_obj.save()
                            try:
                                email_notification.send_email(
                                    transaction_master.booking.guest_info.email,
                                    'Property Booking Confirmation',
                                    '',
                                    'Rental Booking Confirmed',
                                    email_data
                                )
                            except Exception as e:
                                print(f'Excption while sending email (success case) {e}')

                        else:
                            d.update({'booking_status': 'failed', 'pms_error_msg': msg, 'pms_status_code': pms_status_code})

                            try:
                                email_notification.send_email(
                                    transaction_master.booking.guest_info.email,
                                    'Property Booking Failed',
                                    '',
                                    'Rental Booking Failed',
                                    email_data
                                )
                            except Exception as e:
                                print(f'Excption while sending email (failed case) {e}')

                    # if payment transaction failed
                    elif d['transaction_status'] == 'failed':
                        status_code = 400
                        d.update({'booking_status': 'failed'})
                        try:
                            email_notification.send_email(
                                transaction_master.booking.guest_info.email,
                                'Property Booking Failed',
                                '',
                                'Rental Booking Failed',
                                email_data
                            )
                        except Exception as e:
                            print(f'Exception while sending email (failed case) {e}')

                try:
                    d.update({'data.message': transaction_master.payment_gateway_resp.get('data.message', '')})
                except Exception as e:
                    pass

                if status_code == 200:
                    return Response(util.success(self, d))
                else:
                    return Response(util.error(self, msg='Booking failed', errmsg=d))
            else:
                return Response(util.error(self, msg=msg, errmsg=msg))

        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))


class BookingAvailabilityAPIView(APIView):

    def post(self, request, property_uid):
        try:
            checkin_date_str = request.data.get('checkin_date')
            checkout_date_str = request.data.get('checkout_date')

            if not (checkin_date_str and checkout_date_str):
                raise Exception('required: checkin_date, checkout_date.')

            checkin_date = datetime.datetime.strptime(checkin_date_str, '%Y-%m-%d')
            checkout_date = datetime.datetime.strptime(checkout_date_str, '%Y-%m-%d')
            
            length_of_stay = (checkout_date - checkin_date).days
            if checkin_date.date() < datetime.date.today():
                raise Exception(f"checkin_date: {checkin_date} should be greater than or equal to today.")

            if checkout_date < checkin_date:
                raise Exception(f"checkout_date should be greater than or equal to checkin_date.")

            f = PropertyService.is_available(property_uid=property_uid, from_date=checkin_date_str, to_date=checkout_date_str)
            property_obj = PropertyModel.objects.get(property_uid = property_uid)
            if property_obj.min_stay > length_of_stay  :
                raise Exception(f"Minimum stay of this proerty is {property_obj.min_stay}, Please change checkin and checkout date")
            d = {'is_available': f, 'checkin_date': checkin_date, 'checkout_date': checkout_date, 'property_uid': property_uid}
            return Response(util.success(self, msg=d))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong.', str(e)))


class BillingEstimationAPIView(APIView):

    def get(self, request, property_uid):
        try:
            data = PropertyService.get_estimation(
                property_uid=property_uid,
                guests=request.query_params.get('guests'),
                checkin_date=request.query_params.get('checkin_date'),
                checkout_date=request.query_params.get('checkout_date'),
                coupon_code=request.query_params.get('coupon_code'),
            )
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong.', str(e)))


class PromocodeVerificationAPIView(APIView):

    def post(self, request, coupon_code):
        try:
            coupon = PropertyService.verify_rental_coupon(coupon_code=coupon_code)
            if coupon:
                data = {
                    "code": coupon.code,
                    "coupon_type": coupon.ctype,
                    "value": coupon.value
                }
                return Response(util.success(self, data))
            else:
                return Response(util.error(self, 'Invalid promo code.', 'Invalid promo code.'))
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))


class RandomHeroSecAPIView(APIView):
    def get(self, request):
        return Response(util.success(self, msg=get_random_data()))


class IsGuestUserAPIView(APIView):

    def get(self, request, email):
        f = True if User.objects.filter(email=email).first() else False
        d = {'is_guest_user': not f}
        return Response(util.success(self, msg=d))


def create_booking_master_dict_data(obj, req_data, estimation_data):
    booking_data = {
        "created_by": req_data['created_by'],
        "checkin_date": req_data['checkin_date'],
        "checkout_date": req_data['checkout_date'],
        "length_of_stay": estimation_data['nights'],
        "number_of_guests": estimation_data['guests'],
        "pms_source": obj['lead']['source'],
        "pms_lead_uid": obj['lead']['uid'],
        "pms_property_uid": obj['lead']['propertyUid'],
        "pms_booking_status": obj['lead']['status'],
        "pms_booking_type": obj['lead']['type'],
        "promo_code": estimation_data['coupon_code'],
        "promo_code_type": None,
        "promo_code_value": 0,
        "discount_amount": req_data['discount_amount'],  # estimation_data['discount'],
        "tax_fee": req_data['tax_fee'],  # estimation_data['service_fee'],
        "cleaning_fee": req_data['cleaning_fee'],  # estimation_data['cleaning_fee'],
        "sub_total": req_data['sub_total'],  # estimation_data['sub_total'],
        "gross_total": req_data['gross_total'],  # estimation_data['gross_total'],
        "currency": req_data['currency'],
        "guest_info": {
            "first_name": req_data.get('first_name'),
            "last_name": req_data.get('last_name'),
            "email": req_data.get('email'),
            "phone_code": req_data.get('phone_code'),
            "phone_number": req_data.get('phone_number'),
            "country": req_data.get('country')
        }
    }
    return booking_data


class ContactUsDetailsAPIView(APIView):

    def post(self, request):
        try:
            serializer = ContactUsDetailsSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Contact information saved successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)))

    def get(self, request):
        try:
            search = request.query_params.get('search')
            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            contact_us_rental = ContactUsRentalDetails.objects.all().order_by("-id")
            paginated_queryset = paginator.paginate_queryset(contact_us_rental, request)
            serializers = ContactUsDetailsSerializer(paginated_queryset, many=True).data

            context = {
                "contact_us": serializers,
                "contact_us-count": contact_us_rental.count()
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)))


class ContactUsDetailsCSVAPIView(APIView):

    def get(self, request):
        try:
            contact_us_rental = ContactUsRentalDetails.objects.all().order_by("-id")
            serializers = ContactUsDetailsSerializer(contact_us_rental, many=True).data
            return Response(util.success(self, serializers))
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)))


# class CacheAPIView(APIView):

#     def post(self, request):
#         try:
#             action, key = request.data['action'], request.data['key']
#             if action == 'reset' and key == 'reset-cache-as-per-internal-request':
#                 Cache.cache_data.clear()
#                 return Response(util.success(self, msg='cache cleared successfully....'))
#             elif action == 'show' and key == 'show-cache-keys-as-per-internal-request':
#                 return Response(util.success(self, list(Cache.cache_data.keys())))
#             elif action == 'show-result' and key == 'show-cache-result-as-per-internal-request':
#                 cache_key = request.data['cache_key']
#                 return Response(util.success(self, Cache.cache_data.get(cache_key, None)))
#             else:
#                 raise Exception('invalid action....!')
#         except Exception as e:
#             return Response(util.error(self, 'Something went wrong', str(e)))
        
class PropertiesCitiesAPIView(APIView):
    def get(self, request):
        try:
            unique_cities = (
                PropertyAddress.objects.exclude(city__isnull=True)
                .exclude(city__exact="")
                .values_list('city', flat=True)
                .distinct()
            )
            data = util.success(self, msg={})
            data['message'] = {
                "cities": unique_cities,
            }
            return Response(data)
        except Exception as e:
            return Response(util.error(self, msg='Something went wrong', errmsg=str(e)))

class CheckoutGiftCities(APIView):

    def get(self, request):
        try:
            gifts = Gift.objects.all()
            serializer = GiftSerializer(gifts, many=True)
            data = util.success(self, msg={})
            data['message'] = {
                    "cities": serializer.data,
                }
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)))
        return Response(data)
    def post(self, request):
        try:
            serializer = GiftSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Gift City created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)))
            
    def put(self, request, gift_id):
        try:
            if not gift_id:
                return Response(util.error(self, 'Gift ID is required.'))

            gift = Gift.objects.filter(id=gift_id).first()
            if not gift:
                return Response(util.error(self, 'Gift not found.'))

            serializer = GiftSerializer(gift, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Gift City updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong.'.title(), str(e)))

    def delete(self, request, gift_id=None):
        try:
            if not gift_id:
                return Response(util.error(self, 'Gift ID is required.'))

            gift = Gift.objects.filter(id=gift_id).first()
            if not gift:
                return Response(util.error(self, 'Gift not found.'))

            gift.delete()
            return Response(util.success(self, 'Gift City deleted successfully.'.title()))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong.'.title(), str(e)))