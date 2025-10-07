from apps.investor.models import Wallet
from apps.investor.services import services


class Portfolio:

    @classmethod
    def get_investor_portfolio(cls, user_id):
        data = {
            "portfolio_value": {
                "amount": services.get_user_total_investment(user_id=user_id),
                "currency": "EGP"
            },
            "key_financials": {
                "monthly_income": {"amount": 0, "currency": "EGP"},
                "total_income": {"amount": 0, "currency": "EGP"},
                "capital_appreciation": {"amount": 0, "currency": "EGP"}
            },
            "quick_insights": {
                "number_of_properties": services.get_total_share_purchased_and_properties_count(user_id=user_id)['properties_count'],
                "portfolio_occupancy": 0,
                "annualised_rental_yield": 0
            }
        }

        return data


class UserWalletDashboardOverview:

    @staticmethod
    def get_wallet_dashboard_data(user_id):
        wallet = Wallet.objects.filter(user_id=user_id).first()
        curr_bal, currency = 0, 'EGP'
        if wallet:
            curr_bal = wallet.current_balance
            currency = wallet.currency

        data = {
            "wallet": {
                "cash_balance": curr_bal,
                "currency": currency
            },
            "total_rewards_earned": {
                "amount": 0,
                "currency": currency
            },
            "quick_insights": [

            ],
            "cards": [

            ],
            "banks": [

            ]
        }

        return data
