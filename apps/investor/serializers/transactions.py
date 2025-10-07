from rest_framework import serializers

from apps.investor.models import WalletTransaction, WalletLog, UserOrder


class WalletTransactionSerializer(serializers.ModelSerializer):

    class Meta:
        model = WalletTransaction
        fields = '__all__'


class WalletLogSerializer(serializers.ModelSerializer):

    class Meta:
        model = WalletLog
        fields = '__all__'


class UserOrderSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserOrder
        fields = '__all__'
