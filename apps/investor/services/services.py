from django.db.models import Sum

from apps.investor.models import WalletTransaction, UserOrder


def get_user_total_investment(user_id):
    # returns float value
    total_investment = 0.0
    queryset = WalletTransaction.objects.values('wallet__user_id').filter(
        wallet__user_id=user_id, transaction_type__iexact='investment', status__iexact='completed'
    ).annotate(total_investment=Sum('amount'))

    if queryset.exists():
        total_investment = queryset[0]['total_investment']
    return total_investment


def get_user_total_credit_amount(user_id):
    # returns float value
    total_credit = 0.0
    queryset = WalletTransaction.objects.values('wallet__user_id').filter(
        wallet__user_id=user_id, transaction_type__iexact='credit', status__iexact='completed'
    ).annotate(total_credit=Sum('amount'))

    if queryset.exists():
        total_credit = queryset[0]['total_credit']
    return total_credit


def get_purchased_shares_group_by_property(user_id):
    # returns [ {'property_id': 80, 'shares_purchased': 10}, {'property_id': 40, 'shares_purchased': 10} ]
    queryset = UserOrder.objects.filter(
        user_id=user_id, status='completed'
    ).values('property_id').annotate(shares_purchased=Sum('number_of_shares_purchased'))

    return list(queryset)


def get_total_share_purchased_and_properties_count(user_id):
    # returns {'properties_count': 0, 'shares_count': 0}
    data = get_purchased_shares_group_by_property(user_id=user_id)
    return {'properties_count': len(data), 'shares_count': sum([i['shares_purchased'] for i in data])}
