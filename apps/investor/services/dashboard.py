from django.db.models import Sum

from apps.investor.models import UserOrder, WalletTransaction


class Dashboard:

    @classmethod
    def get_total_investment(cls, user_id):
        user_orders = UserOrder.objects.filter(status='completed', user_id=user_id)
        total_investment = sum([i.total_amount for i in user_orders])

        try:
            recent_rec_date = user_orders.order_by('-transaction_time').first().transaction_time.strftime('%B %d, %Y')
        except:
            recent_rec_date = ''

        data = {
            "total_investment": total_investment,
            "currency": "EGP",
            "profit_percent": '-',
            "till_date": recent_rec_date
        }

        return data

    @classmethod
    def get_portfolio_data(cls, user_id):
        user_orders = UserOrder.objects.values('user', 'property').filter(status='completed', user_id=user_id).annotate(
            total_shares=Sum('number_of_shares_purchased')
        )
        try:
            latest_date = UserOrder.objects.latest('transaction_time').transaction_time.strftime('%d %B %Y')
        except:
            latest_date = ''

        data = {
            "shares": {
                "purchased": sum([i['total_shares'] for i in user_orders]),
                "number_of_properties": user_orders.count(),
                "date": latest_date
            },
            "performance": {
                "percentage": 0,
                "date": "1-January-2025"
            }
        }
        return data

    @classmethod
    def get_transaction_history(cls, user_id):
        transactions = WalletTransaction.objects.filter(wallet__user_id=user_id, status='completed')
        data = []
        for txn in transactions:
            temp = {
                "source": "Manage by admin",
                "transaction_number": txn.transaction_number,
                "status": "completed",
                "timestamp": txn.transaction_time,
                "amount": "0",
                "transaction_note": ""
            }
            if txn.transaction_type == 'investment':
                if hasattr(txn, 'order'):
                    temp["transaction_note"] = f"Invested in {txn.order.property.title}"
                else:
                    temp["transaction_note"] = f"Invested in na"
                temp["amount"] = f"-${txn.amount}"

            elif txn.transaction_type == 'credit':
                temp["transaction_note"] = "Amount Deposit"
                temp["amount"] = f"+${txn.amount}"

            data.append(temp)

        return data
