from rest_framework import serializers

from apps.billing.models import Invoice
from apps.master.models import Specification
from apps.payments.models import (
    PaymentGatewayCustomer, LineItem, ExtraCharges, AddhocInvoice, Discount, NewSubscriptionData, BillinCycle,
    AssignCoupon, DigitalBudget, UsagesCount, TotalDigitalBudget, DigitalBudgetCategory, CustomerUsageHistory
)
from apps.properties.models import PropertySpecification
from apps.referral.models import Coupon, CouponAssignment
from apps.users.models import UserAuth


class UserDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAuth
        fields = ('id', 'email')


class ChoiceField(serializers.ChoiceField):
    def to_representation(self, obj):
        try:
            return self._choices[obj]
        except KeyError:
            key_type = type(list(self.choices.keys())[0])
            key = key_type(obj)
            return self._choices[key]

    def to_internal_value(self, data):
        if isinstance(data, str) and data not in self.choice_strings_to_values:
            choice_name_map = {v: k for k, v in self._choices.items()}
            data = choice_name_map.get(data)
        return super(ChoiceField, self).to_internal_value(data)


class MultipleChoiceField(serializers.MultipleChoiceField):
    def to_representation(self, value):
        return super(MultipleChoiceField, self).to_representation(value)

    def to_internal_value(self, data):
        return super(MultipleChoiceField, self).to_internal_value(data)


class DynamicFieldsModelSerializer(serializers.ModelSerializer):
    """
    A ModelSerializer that takes an additional `fields` argument that
    controls which fields should be displayed.
    """

    def __init__(self, *args, **kwargs):
        # Don't pass the 'fields' arg up to the superclass
        fields = kwargs.pop('fields', None)

        # Instantiate the superclass normally
        super(DynamicFieldsModelSerializer, self).__init__(*args, **kwargs)

        if fields is not None:
            # Drop any fields that are not specified in the `fields` argument.
            allowed = set(fields)
            existing = set(self.fields)
            for field_name in existing - allowed:
                self.fields.pop(field_name)


class PaymentGatewayCustomerSerializer(serializers.ModelSerializer):
    user_id = UserDetailSerializer(read_only=True)

    # user_profile = serializers.SerializerMethodField()
    class Meta:
        model = PaymentGatewayCustomer
        fields = "__all__"

    # def get_user_profile(self,obj):
    #     obj_profile = ProfileTable.objects.get(user_auth = obj.id)
    #     serializer=ProfileTableSerializers(obj_profile).data
    #     return serializer


class LineItemSerializer(serializers.ModelSerializer):
    totalPrice = serializers.SerializerMethodField()

    class Meta:
        model = LineItem
        fields = "__all__"

    def get_totalPrice(self, obj):
        return str(float(obj.unitPrice) * obj.quantity)


class ExtraChargesSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExtraCharges
        fields = "__all__"


class AddhocInvoiceSerializer(serializers.ModelSerializer):
    discounts = serializers.SerializerMethodField()
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    bedroomcount = serializers.SerializerMethodField()
    bathroomcount = serializers.SerializerMethodField()
    property_image = serializers.FileField(read_only=True, source="property_id.main_image")

    class Meta:
        model = AddhocInvoice
        fields = "__all__"

    def get_discounts(self, obj):
        discounts = Discount.objects.filter(AddhocInvoice_id=obj.id)
        return DiscountSerializer(discounts, many=True).data

    def get_bedroomcount(self, obj):
        obj_specification_bedroom = Specification.objects.filter(specification_name="Bedroom").first()
        if obj_specification_bedroom and obj.property_id != None:
            propertyspecification = PropertySpecification.objects.filter(
                property_id=obj.property_id.id,
                specification_id=obj_specification_bedroom).first()
            if propertyspecification:
                bedroomcount = propertyspecification.quantity
            else:
                bedroomcount = 0
        else:
            bedroomcount = 0
        return bedroomcount

    def get_bathroomcount(self, obj):
        obj_specification_bathroom = Specification.objects.filter(specification_name="Bathroom").first()
        if obj_specification_bathroom and obj.property_id != None:
            propertyspecification = PropertySpecification.objects.filter(
                property_id=obj.property_id.id,
                specification_id=obj_specification_bathroom).first()

            if propertyspecification:
                bathroomcount = propertyspecification.quantity
            else:
                bathroomcount = 0
        else:
            bathroomcount = 0
        return bathroomcount


class InvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = "__all__"


class DiscountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Discount
        fields = "__all__"

    # class dummySerializer(serializers.ModelSerializer):


#     class Meta:
#         model= DevDummy
#         fields = "__all__"   


class SubscriptionDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewSubscriptionData
        fields = "__all__"

    # class NewSubsbaseAddedDataSerializer(serializers.ModelSerializer):


#     addhoc_invoice = AddhocInvoiceSerializer()

#     class Meta:
#         model= NewSubscriptionData
#         fields = "__all__" 

class BillinCycleSerilizer(serializers.ModelSerializer):
    class Meta:
        model = BillinCycle
        fields = '__all__'


class NewSubscriptionDataidSerializer(serializers.ModelSerializer):
    # subsbasecustomerobj = SubsbaseCustomerserializer()
    class Meta:
        model = NewSubscriptionData
        fields = ['id', 'paymentgatewaycustomerobj', 'propertyobj', 'planCode', 'plan', 'status', 'currency']


class PaymentGatewayCustomerserializer(serializers.ModelSerializer):
    user_id = UserDetailSerializer(read_only=True)
    subscription_data = serializers.SerializerMethodField()

    class Meta:
        model = PaymentGatewayCustomer
        fields = ['id', 'user_id', 'subscription_data']

    def get_subscription_data(self, obj):
        plan_code = self.context.get('plan_code')
        eventobj = NewSubscriptionData.objects.filter(paymentgatewaycustomerobj=obj, planCode=plan_code)
        newsubscriptionidlist = eventobj.values_list('id', flat=True)
        bilincucleobj = BillinCycle.objects.filter(NewSubscriptionDataobj_id__in=newsubscriptionidlist)
        eventserializer1 = NewSubscriptionDataidSerializer(eventobj, many=True)
        eventserializer2 = BillinCycleSerilizer(bilincucleobj, many=True)
        return eventserializer1.data, eventserializer2.data


class NewSubscriptionDataSerializer(serializers.ModelSerializer):
    paymentgatewaycustomerobj = PaymentGatewayCustomerserializer()

    class Meta:
        model = NewSubscriptionData
        fields = '__all__'


class EndDateOfSubscriptionDataSerializer(serializers.ModelSerializer):
    otherBills = serializers.SerializerMethodField()

    class Meta:
        model = NewSubscriptionData
        fields = ('plan', 'currency', 'currentBillingCycleEnd', 'otherBills')

    def get_otherBills(self, obj):
        return self.context.get('total_sum', 0)


class AdhocInvoiceSerilaizerWithAllData(DynamicFieldsModelSerializer):
    lineitems = serializers.SerializerMethodField()
    extracharges = serializers.SerializerMethodField()
    discounts = serializers.SerializerMethodField()
    useremail = serializers.CharField(read_only=True, source="user_id.email")
    property_name = serializers.CharField(read_only=True, source="property_id.title")

    class Meta:
        model = AddhocInvoice
        fields = "__all__"

    def get_lineitems(self, obj):
        line_items = LineItem.objects.filter(addhocInvoice_id=obj.id)
        return LineItemSerializer(line_items, many=True).data

    def get_extracharges(self, obj):
        extra_charges = ExtraCharges.objects.filter(AddhocInvoice_id=obj.id)
        return ExtraChargesSerializer(extra_charges, many=True).data

    def get_discounts(self, obj):
        discounts = Discount.objects.filter(AddhocInvoice_id=obj.id)
        return DiscountSerializer(discounts, many=True).data


class GetAddhocInvoiceSerializer(serializers.ModelSerializer):
    useremail = serializers.CharField(read_only=True, source="user_id.email")

    class Meta:
        model = AddhocInvoice
        fields = "__all__"


class CreateCouponSerializer(serializers.ModelSerializer):
    # Your existing fields go here

    edit_button_enabled = serializers.SerializerMethodField()

    def get_edit_button_enabled(self, obj):
        # Check if the coupon is assigned to any user.
        is_assigned = AssignCoupon.objects.filter(coupon_id=obj).exists()
        return not is_assigned  # Return False if assigned, True if not assigned

    class Meta:
        model = Coupon
        fields = '__all__'


class DigitalBudgetSerializer(serializers.ModelSerializer):
    coupon_code = serializers.SerializerMethodField()
    category_name = serializers.CharField(source="DigitalBudgetCategory_id.category_name")

    class Meta:
        model = DigitalBudget
        fields = '__all__'

    def get_coupon_code(self, obj):
        if obj.coupon_id and obj.coupon_id.coupon_id:
            return obj.coupon_id.coupon_id.coupon_code
        return None


# class DigitalBudgetCategorySerializer(serializers.ModelSerializer):
#     class Meta:
#         model = DigitalBudgetCategory
#         fields = ['id', 'category_name'] 

class UsagesCountDateInvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = UsagesCount
        fields = "__all__"


class AssignCouponSerializer(serializers.ModelSerializer):
    coupon_name = serializers.CharField(read_only=True, source="coupon.name")
    coupon_code = serializers.CharField(read_only=True, source="coupon.code")
    coupon_value = serializers.CharField(read_only=True, source="coupon.value")
    coupon_type = serializers.CharField(read_only=True, source="coupon.ctype")
    end_date = serializers.CharField(read_only=True, source="coupon.end_date")
    email = serializers.CharField(read_only=True, source="user_id.email")
    digital_budget_category_name = serializers.CharField(read_only=True,
                                                         source="DigitalBudgetCategory_id.category_name")
    usage_count = serializers.SerializerMethodField()

    class Meta:
        model = AssignCoupon
        fields = "__all__"

    # def get_usage_count(self, obj):
    #     # Calculate the usage count for the current coupon
    #     return CustomerUsageHistory.objects.filter(couponcode=obj.coupon_id.coupon_code).count()

    def get_usage_count(self, obj):
        # Calculate the usage count for the current coupon
        usage_count_data = UsagesCount.objects.filter(coupon_id=obj.coupon.id, apply_coupon_status=True)
        serializer = UsagesCountDateInvoiceSerializer(usage_count_data, many=True)
        return serializer.data


class AssignCouponToUserSerializer(serializers.ModelSerializer):
    user_id = serializers.CharField(read_only=True, source="user_id.first_name")

    class Meta:
        model = AssignCoupon
        fields = ('user_id',)


class TransationSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(read_only=True, source="DigitalBudgetCategory_id.category_name")

    class Meta:
        model = TotalDigitalBudget
        fields = '__all__'


class DigitalBudgetCategorySerializer(serializers.ModelSerializer):
    Total_Balance = serializers.SerializerMethodField()

    def get_Total_Balance(self, obj):
        total_digital_budget_obj = TotalDigitalBudget.objects.filter(DigitalBudgetCategory_id=obj).first()
        if total_digital_budget_obj:
            return total_digital_budget_obj.Total_Balance
        return 0

    class Meta:
        model = DigitalBudgetCategory
        fields = ['id', 'category_name', 'Total_Balance']


class UsagesCountSerializer(serializers.ModelSerializer):
    coupon_name = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.coupon_name")
    coupon_code = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.coupon_code")
    coupon_value = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.coupon_value")
    coupon_type = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.coupon_type")
    end_date = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.end_date")
    email = serializers.CharField(read_only=True, source="user_id.email")

    class Meta:
        model = UsagesCount
        fields = '__all__'


class AssignCouponWithStatusSerializer(serializers.ModelSerializer):
    coupon_name = serializers.CharField(read_only=True, source="coupon.name")
    coupon_code = serializers.CharField(read_only=True, source="coupon.code")
    coupon_value = serializers.CharField(read_only=True, source="coupon.value")
    coupon_type = serializers.CharField(read_only=True, source="coupon.ctype")
    end_date = serializers.CharField(read_only=True, source="coupon.end_date")
    apply_coupon_status = serializers.SerializerMethodField()

    def get_apply_coupon_status(self, obj):
        # Check if the coupon has been applied for the given user and invoice.
        user_id = self.context.get('user_id')
        invoice_id = self.context.get('invoice_id')
        is_applied = UsagesCount.objects.filter(
            user_id=user_id,
            invoice_id=invoice_id,
            assigncoupon_id=obj.id,
            apply_coupon_status=True
        ).exists()
        return is_applied  # Return True if applied, False if not applied

    class Meta:
        model = CouponAssignment
        fields = '__all__'


class CustomerUsageHistoryCouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = "__all__"


class CustomerUsageHistorySerializer(serializers.ModelSerializer):
    coupon_id = CustomerUsageHistoryCouponSerializer()

    class Meta:
        model = CustomerUsageHistory
        fields = '__all__'


class UsagesCountSerializer(serializers.ModelSerializer):
    coupon_name = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.coupon_name")
    coupon_code = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.coupon_code")
    coupon_value = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.coupon_value")
    coupon_type = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.coupon_type")
    end_date = serializers.CharField(read_only=True, source="assigncoupon_id.coupon_id.end_date")
    email = serializers.CharField(read_only=True, source="user_id.email")

    class Meta:
        model = UsagesCount
        fields = '__all__'


class AssignCouponWithStatusSerializerNew(serializers.ModelSerializer):
    coupon_name = serializers.CharField(read_only=True, source="coupon_id.coupon_name")
    coupon_code = serializers.CharField(read_only=True, source="coupon_id.coupon_code")
    coupon_value = serializers.CharField(read_only=True, source="coupon_id.coupon_value")
    coupon_type = serializers.CharField(read_only=True, source="coupon_id.coupon_type")
    end_date = serializers.CharField(read_only=True, source="coupon_id.end_date")
    apply_coupon_status = serializers.SerializerMethodField()

    def get_apply_coupon_status(self, obj):
        # Check if the coupon has been applied for the given user and invoice.
        user_id = self.context.get('user_id')
        UserHolidayBookingRec_id = self.context.get('UserHolidayBookingRec_id')

        is_applied = UserHolidayBookingRec.objects.filter(
            id=UserHolidayBookingRec_id, coupoun_id=obj.coupon_id
        ).exists()

        # if UserHolidayBookingRecobj.coupoun_applied_status :
        #     is_applied=True
        # else:
        #     is_applied=False

        return is_applied  # Return True if applied, False if not applied

    class Meta:
        model = AssignCoupon
        fields = '__all__'


