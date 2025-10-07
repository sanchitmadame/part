
class Referral:

    @classmethod
    def get_referral_overview(cls, user_id):
        data = {
            "total_rewards_earned": {
                "currency": "EGP",
                "amount": 0
            },
            "cashback": {
                "currency": "EGP",
                "amount": 0
            },
            "referrals": {
                "currency": "EGP",
                "amount": 0
            },
            "promotions": {
                "currency": "EGP",
                "amount": 0
            }
        }

        return data
