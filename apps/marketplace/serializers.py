from datetime import datetime

from django.utils import timezone
from rest_framework import serializers

from apps.booking.booking_model import Booking
from apps.marketplace.models import PropertyResalePurchaseLead, ResaleProperty, ShareTransferOTPVerifyStatus
from apps.properties.models import PropertyPurchaseLead, PropertyPricing
from apps.properties.serializers import PropertyPricingSerializers, PropertyPurchaseLeadSerializer
from apps.profiles.models import UserProfileDetail
from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer
from apps.accounts.models import User


class BookingHistorySerializer(serializers.ModelSerializer):
    days_used = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = ['id', 'start_date', 'end_date', 'booking_status', 'days_used']

    def get_days_used(self, obj):
        try:
            booking_obj = Booking.objects.get(id=obj.id)
            start_date = booking_obj.start_date
            end_date = booking_obj.end_date
            days_difference = (end_date.date() - start_date.date()).days
            return days_difference
        except Booking.DoesNotExist:
            return None


class PropertyResalePurchaseLeadStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyResalePurchaseLead
        fields = '__all__'


class ResalePropertySerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(read_only=True, source="user.primary_email")
    user_id = serializers.CharField(read_only=True, source="user.user_id")
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    full_name = serializers.CharField(read_only=True, source="user.userprofiledetail.first_name")
    purchase_date = serializers.SerializerMethodField()
    months_since_purchase = serializers.SerializerMethodField()
    base_currency = serializers.SerializerMethodField()
    closing_price = serializers.SerializerMethodField()
    propertyresalestatus = serializers.SerializerMethodField()

    class Meta:
        model = ResaleProperty
        fields = '__all__'

    def get_purchase_date(self, obj):
        try:
            purchase_date = PropertyPurchaseLead.objects.get(user=obj.user, property_id=obj.property_id.id).closing_date
            return purchase_date
        except PropertyPurchaseLead.DoesNotExist:
            purchase_date = 0
            return purchase_date

    def get_closing_price(self, obj):
        try:
            closing_price = PropertyPurchaseLead.objects.get(user=obj.user, property_id=obj.property_id.id).closing_price
            return closing_price
        except PropertyPurchaseLead.DoesNotExist:
            closing_price = 0
            return closing_price

    def get_full_name(self, obj):
        full_name = obj.user.userprofiledetail.first_name
        return full_name

    def get_months_since_purchase(self, obj):
        try:
            purchase_date = PropertyPurchaseLead.objects.get(user=obj.user, property_id=obj.property_id.id).closing_date
        except PropertyPurchaseLead.DoesNotExist:
            purchase_date = 0

        if purchase_date != 0 and purchase_date != None:
            purchase_date = datetime.combine(purchase_date, datetime.min.time())
            current_date = datetime.now()
            months_since_purchase = (current_date.year - purchase_date.year) * 12 + current_date.month - purchase_date.month
        else:
            months_since_purchase = 0
        return months_since_purchase

    def get_base_currency(self, obj):
        try:
            obj_propertypricing = PropertyPricing.objects.get(property_id=obj.property_id.id, base_currency=True)
            serializers_propertypricing = PropertyPricingSerializers(obj_propertypricing).data
            return serializers_propertypricing
        except:
            serializers_propertypricing = []
            return serializers_propertypricing

    def get_propertyresalestatus(self, obj):
        obj_propertyresalestatus = PropertyResalePurchaseLead.objects.filter(resaleproperty_id=obj.id, status=2).first()
        # serializers_propertyresalestatus = PropertyResalePurchaseLeadStatusSerializer(obj_propertyresalestatus, many=True).data
        if obj_propertyresalestatus:
            status = obj_propertyresalestatus.status
        else:
            status = 0
        return status


class ShareTransferOTPVerifyStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShareTransferOTPVerifyStatus
        fields = '__all__'


class PropertyResalePurchaseLeadSerializer(serializers.ModelSerializer):
    old_user_email = serializers.SerializerMethodField()
    new_user_email = serializers.SerializerMethodField()
    old_user_purchaserequest_lead = serializers.SerializerMethodField()
    old_user_otp_expired_status = serializers.SerializerMethodField()
    new_user_otp_expired_status = serializers.SerializerMethodField()
    otp_verify_status = serializers.SerializerMethodField()

    class Meta:
        model = PropertyResalePurchaseLead
        fields = '__all__'

    def get_old_user_purchaserequest_lead(self, obj):
        try:
            obj_propertypurchaselead = PropertyPurchaseLead.objects.get(id=obj.old_user_purchaserequest_lead.id)
            serializers_propertypurchaselead = PropertyPurchaseLeadSerializer(obj_propertypurchaselead).data
            return serializers_propertypurchaselead
        except:
            serializers_propertypurchaselead = []
            return serializers_propertypurchaselead

    def get_old_user_email(self, obj):
        try:
            obj_old_user = User.objects.get(user_id=obj.old_user.user_id)
            serializers_user = UserProfileDetailSerializer(obj_old_user.userprofiledetail).data
            return serializers_user
        except:
            serializers_user = []
            return serializers_user

    def get_new_user_email(self, obj):
        try:
            obj_new_user = User.objects.get(user_id=obj.new_user.user_id)
            serializers_user = UserProfileDetailSerializer(obj_new_user.userprofiledetail).data
            return serializers_user
        except:
            serializers_user = []
            return serializers_user

    def get_old_user_otp_expired_status(self, obj):
        try:
            obj_user = User.objects.get(user_id=obj.old_user.user_id)
            now = timezone.now()
            otp_expire_status = False
            if (now > obj_user.otp_expire_at):
                otp_expire_status = True
            return otp_expire_status
        except:
            otp_expire_status = True
            return otp_expire_status

    def get_new_user_otp_expired_status(self, obj):
        try:
            obj_user = User.objects.get(user_id=obj.new_user.user_id)
            now = timezone.now()
            otp_expire_status = False
            if (now > obj_user.otp_expire_at):
                otp_expire_status = True
            return otp_expire_status
        except:
            otp_expire_status = True
            return otp_expire_status

    def get_otp_verify_status(self, obj):
        try:
            obj_otpverify_status = ShareTransferOTPVerifyStatus.objects.get(propertyresalepurchaselead_id=obj.id)
            serializers_otpverify_status = ShareTransferOTPVerifyStatusSerializer(obj_otpverify_status).data
            return serializers_otpverify_status
        except:
            serializers_otpverify_status = None
            return serializers_otpverify_status
