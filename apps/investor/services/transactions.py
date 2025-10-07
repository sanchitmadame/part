from django.db.models import Sum

from apps.investor.models import Wallet, WalletTransaction, SharePurchaseLimitMaster, UserOrder, UserOrderLegalDocument


class Transaction:

    @classmethod
    def recharge_wallet(cls, user_id, amount):
        try:
            if amount <= 0:
                raise ValueError('Invalid amount, amount should be greater than 0'.title())

            wallet = Wallet.objects.get(user_id=user_id)

            # check wallet status is active or not
            if wallet.status.lower() != 'active':
                return None, f'Your wallet status is: {wallet.status}'.title()

            transaction_data = {
                'wallet': wallet, 'amount': amount, 'transaction_type': 'credit', 'status': 'completed',

            }
            transaction = WalletTransaction.objects.create(**transaction_data)
            return transaction, 'success'
        except Wallet.DoesNotExist as e:
            return None, 'Wallet Not Available For Selected User.'.title()
        except Exception as e:
            return None, str(e)

    @classmethod
    def purchase_share(cls, user_id, property_id, number_of_shares, purchase_date, per_share_price, legal_document, currency):

        # checking number of purchase share quantity is valid
        if number_of_shares < 1:
            return False, f'invalid number_of_shares: {number_of_shares}.'.title()

        # fetch wallet of user
        wallet = Wallet.objects.filter(user_id=user_id).first()
        if not wallet:
            return False, f'wallet not created for given user {user_id}'.title()

        # check wallet status is active or not
        if wallet.status.lower() != 'active':
            return None, f'Your wallet status is: {wallet.status}'.title()

        # fetching purchase-limit for given property
        purchase_limit = SharePurchaseLimitMaster.objects.filter(property_id=property_id).first()
        if not purchase_limit:
            return False, f'share purchase limit not set for the given property {property_id}'.title()

        # fetching previous user orders on given property with status pending & completed
        previous_order = UserOrder.objects.values('user_id').filter(
            user_id=user_id, property_id=property_id, status__in=('completed', 'pending')
        ).annotate(shares_purchased=Sum('number_of_shares_purchased'))

        if previous_order.exists():
            prev_shares_purchased = previous_order[0]['shares_purchased']
        else:
            prev_shares_purchased = 0

        # checking is previous purchased shares exceeding the max-share-quantity limit
        if prev_shares_purchased >= purchase_limit.max_share_qty:
            return False, f'Purchase request rejected: User has exceeded the allowed purchase share limit for this property.'

        # checking asked purchasing quantity of shares exceeding the max-share-quantity limit
        if prev_shares_purchased + number_of_shares > purchase_limit.max_share_qty:
            return False, f'Purchase request rejected: User has exceeded the allowed purchase share limit for this property.'

        # calculate billing-amount using manually added per-share-price amount
        billing_amount = per_share_price * number_of_shares

        # checking wallet has sufficient balance
        if wallet.current_balance < billing_amount:
            return False, f'Error: insufficient balance in wallet'.title()

        # creating wallet-transaction
        transaction_data = {'wallet': wallet, 'amount': billing_amount, 'status': 'completed', 'transaction_type': 'investment'}
        try:
            transaction = WalletTransaction.objects.create(**transaction_data)
        except Exception as e:
            return False, str(e).title()

        # creating user-order
        user_order_data = {
            'transaction_time': purchase_date,
            'user': wallet.user,
            'property': purchase_limit.property,
            'transaction': transaction,
            'number_of_shares_purchased': number_of_shares,
            'per_share_price': per_share_price,
            'currency': '',
            'total_amount': billing_amount,
            'status': 'completed'
        }
        try:
            user_order = UserOrder.objects.create(**user_order_data)
        except Exception as e:
            transaction.delete()
            return False, str(e).title()

        try:
            legal_document = UserOrderLegalDocument.objects.create(user_order=user_order, document=legal_document)
        except Exception as e:
            return False, str(e).title()

        return user_order, f'User Order Created Successfully ({user_order.order_number}'
