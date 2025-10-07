from django.db.models import Sum
from django.utils import timezone

from apps.investor.models import WalletLog, WalletTransaction, UserOrder


def create_order_number(user_order):
    total_count = UserOrder.objects.count()
    if user_order.transaction_time:
        ym = user_order.transaction_time.strftime('%Y%m') + '-'
    else:
        ym = ''
    if total_count < 10:
        ym += '00000'
    elif total_count < 100:
        ym += '0000'
    elif total_count < 1000:
        ym += '000'
    elif total_count < 10000:
        ym += '00'
    elif total_count < 100000:
        ym += '0'

    return f'ORD{ym}{user_order.pk}{total_count}'


def create_transaction_number(wallet_transaction):
    total_count = WalletTransaction.objects.count()

    if wallet_transaction.transaction_time:
        ym = wallet_transaction.transaction_time.strftime('%Y%m') + '-'
    else:
        ym = ''

    if total_count < 10:
        ym += '00000'
    elif total_count < 100:
        ym += '0000'
    elif total_count < 1000:
        ym += '000'
    elif total_count < 10000:
        ym += '00'
    elif total_count < 100000:
        ym += '0'

    return f'T{ym}{wallet_transaction.pk}{total_count}'


def create_wallet_log(wallet_transaction):
    try:
        wallet = wallet_transaction.wallet

        wallet_log_data = {
            'wallet_id': wallet.id,
            'transaction_id': wallet_transaction.id,
            'change_type': wallet_transaction.transaction_type,
            'log_message': '',
            'log_time': timezone.now(),
            'previous_balance': (wallet.current_balance - wallet_transaction.amount),
            'new_balance': wallet.current_balance
        }
        wallet_log = WalletLog.objects.create(**wallet_log_data)
        return wallet_log
    except Exception as e:
        pass
    return None


##################################
# Signal Actions section......
##################################

# UserOrder-create
def action_user_order(user_order):
    try:
        if not user_order.transaction_time:
            user_order.transaction_time = timezone.now()

        user_order.order_number = create_order_number(user_order)
        user_order.save()
    except Exception as e:
        print('Exception at: action_user_order(): ', e)


# WalletTransaction-create
def action_wallet_transaction(wallet_transaction):
    try:
        wallet = wallet_transaction.wallet

        transactions = WalletTransaction.objects.values('transaction_type').annotate(
            amount=Sum('amount')
        ).filter(wallet=wallet)

        transactions_data = {
            'credit': 0, 'investment': 0, 'refund': 0, 'withdrawal': 0
        }
        for transaction in transactions:
            transactions_data[transaction['transaction_type']] += transaction['amount']

        # calculating actual wallet balance by transactions-total_credit_amount - transactions-total_investment_amount
        calculated_current_balance = transactions_data['credit'] - transactions_data['investment']

        if wallet_transaction.transaction_type == 'credit':
            wallet.current_balance = calculated_current_balance

        elif wallet_transaction.transaction_type == 'investment':
            wallet.current_balance = calculated_current_balance

        elif wallet_transaction.transaction_type == 'refund':
            pass
            # wallet.current_balance = 0

        elif wallet_transaction.transaction_type == 'withdrawal':
            pass
            # wallet.current_balance = 0
        else:
            raise Exception('Invalid transaction-type')

        # set current time to wallet last-transaction
        wallet.last_transaction = timezone.now()

        # saving wallet
        wallet.save()

        # set wallet_transactions: transation_time & transaction_number & save it
        wallet_transaction.transaction_time = timezone.now()
        wallet_transaction.transaction_number = create_transaction_number(wallet_transaction)
        wallet_transaction.save()

        # creating wallet-transaction log...
        create_wallet_log(wallet_transaction)

    except Exception as e:
        print('Exception at: action_wallet_transaction(): ', e)

