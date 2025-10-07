
from apps.users.models import ProfileTable


class Dashboard:

    @classmethod
    def get_profile_complete_status(cls, user_id):

        data = {
            "profile_status": False,
            "two_step_verification_status": False,
            "preference_status": False
        }
        return data

    @classmethod
    def get_profile(cls, user_id):
        data ={}

        return data

    @classmethod
    def get_language(cls):
        data =[
                {
                "id":1,
                "language_name":"American English",
                "logo_language":"binary_file",
                },
                {
                    "id": 2,
                    "language_name": "English",
                    "logo_language": "binary_file",
                },
                {
                    "id": 3,
                    "language_name": "Hindi",
                    "logo_language": "binary_file",
                }
            ]

        return data

    @classmethod
    def get_currency(cls):
        data = [
                {
                    "id": 2,
                    "currency": "EUR",
                    "currency_symbol": "€",
                },
                {
                    "id": 1,
                    "currency": "EGP",
                    "currency_symbol": "ج.م",
                },
                {
                    "id": 34,
                    "currency": "USD",
                    "currency_symbol": "$",
                },
                {
                    "id": 32,
                    "currency": "INR",
                    "currency_symbol": "₹",
                }
            ]
        return data

    @classmethod
    def get_timezone(cls):
        data = [
                {
                    "id":1,
                    "timezone":"Asia/Kolkata"
                },
                {
                    "id": 2,
                    "timezone": "Africa/Abidjan"
                },
                {
                    "id": 3,
                    "timezone": "Africa/Addis_Ababa"
                }
            ]

        return data

    @classmethod
    def get_preference(cls,user_id):
        data = {
                    "user_id": 1,
                    "language": {
                        "id":1,
                        "language_name":"American English",
                        "logo_language":"binary_file",
                        },
                    "currency": {
                        "id": 2,
                        "currency": "EUR",
                        "currency_symbol": "€",
                        },
                    "timezone":{
                        "id":1,
                        "timezone":"Asia/Kolkata"
                    },
                    "preference_status": True
                }

        return data

    @classmethod
    def get_notification(cls, user_id):
        data = [
                {
                    "id":1,
                    "user": 1,
                    "logo": "binary_file",
                    "title":"New Co-ownership Opportunity",
                    "description":"A new beachfront property is available for co-ownership in miami",
                    "seen_status": True
                },
                {
                    "id": 1,
                    "user": 1,
                    "logo": "binary_file",
                    "title": "Investment Distribution",
                    "description":"A new beachfront property is available for co-ownership in miami",
                    "seen_status": True
                },
                {
                    "id": 1,
                    "user": 1,
                    "logo": "binary_file",
                    "title": "New Booking Request",
                    "description":"A new beachfront property is available for co-ownership in miami",
                    "seen_status": True
                }
            ]

        return data

    @classmethod
    def get_notification_count(cls, user_id):
        data = {
                "all_notification": 23,
                "read_notification": 20,
                "unread_notification":3
                }

        return data


class MyRewards:

    @classmethod
    def get_total_rewards(cls, user_id):
        data = {
                    "currency": "$",
                    "total_rewards_earned": 2345,
                    "current_month_rewards": 23
                }

        return data

    @classmethod
    def get_pending_rewards(cls, user_id):
        data = {
                    "currency": "$",
                    "pending_rewards": 2345
                }

        return data

    @classmethod
    def get_available_withdrawal(cls, user_id):
        data = {
                    "currency": "$",
                    "available_withdrawal": 2345
                }
        return data

    @classmethod
    def get_rewards_history(cls, user_id):
        data = [
                    {
                        "date": "01-01-2025",
                        "type": {
                            "id": 1,
                            "reward_type": "referral"
                        },
                        "description": " account creation bonus",
                        "currency": "$",
                        "amount": 200,
                        "status": "Completed"
                    },
                    {
                        "date": "01-01-2025",
                        "type": {
                            "id": 1,
                            "reward_type": "milestone"
                        },
                        "description": " account creation bonus",
                        "currency": "$",
                        "amount": 200,
                        "status": "Pending"
                    },
                    {
                        "date": "01-01-2025",
                        "type": {
                            "id": 1,
                            "reward_type": "Redemption"
                        },
                        "description": " account creation bonus",
                        "currency": "$",
                        "amount": 200,
                        "status": "Pending"
                    }
                ]

        return data


class Offers:

    @classmethod
    def get_all_offers(cls):
        data = {
                "offers_co_owners": [
                    {
                        "logo":"binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon" : None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    }
                ],
                "offers_investor": [
                    {
                        "logo":"binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon" : None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    }
                ],
                "offers_landlord": [
                    {
                        "logo":"binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon" : None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    }
                ],
            }

        return data

    @classmethod
    def get_co_owners_offers(cls):
        data = [
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon": None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon": None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    }
                ]
        return data

    @classmethod
    def get_investor_offers(cls):
        data =[
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon": None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon": None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    }
                ]
        return data

    @classmethod
    def get_landlord_offers(cls):
        data = [
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon": None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": "01-05-2025",
                        "ribbon": None
                    },
                    {
                        "logo": "binary_file",
                        "offer_title": "20% off on Premium Beach Properties.",
                        "date": None,
                        "ribbon": "Limited period offer"
                    }
                ]
        return data

    @classmethod
    def get_offers_coupon_details(cls):
        data = {
                    "offer_title": "20% off on Premium Beach Properties",
                    "date": None,
                    "ribbon": "Limited period offer",
                    "offer_code":" BV5654C",
                    "description":"Lorem Ipsum is simply dummy text of the printing and typesetting industry. Lorem Ipsum has been the industry's standard dummy text ever since the 1500s",
                    "offer_highlights": [
                        {
                            "title":"20% discount on property share purchase price"
                        },
                        {
                            "title": "20% discount on property share purchase price"
                        },
                        {
                            "title": "20% discount on property share purchase price"
                        },
                    ],
                    "terms_&_condition":[
                        {
                            "title":"this offer is valid for partment gold member."
                        },
                        {
                            "title": "this offer is valid for partment gold member."
                        },
                        {
                            "title": "this offer is valid for partment gold member."
                        },
                        {
                            "title": "this offer is valid for partment gold member."
                        },
                    ]
                }
        return data


class ReferAndEarn :

    @classmethod
    def get_referral_code(cls,user_id):
        data = {
                    "referral_code": "AG34fe"
              }
        return data

    @classmethod
    def get_total_cash_earn(cls, user_id):
        data = {
                    "total_cash_earn": 124,
                    "currency": "$"
        }
        return data

    @classmethod
    def get_pending_cash(cls,user_id):
        data = {
                    "pending_cash": 124,
                    "currency": "$"
                }
        return data

    @classmethod
    def get_customer(cls, user_id):
        data = {
                    "customer": 5,
                    "signup": 2
                }
        return data

    @classmethod
    def get_referral_history(cls, user_id):
        data = [
                    {
                        "profile":{
                            "first_name": "Mayuri",
                            "last_name": "Sonwane"
                            },
                        "amount": "200",
                        "product": {
                            "id": 1,
                            "product_name": "Partment X"
                        },
                        "date": "01-10-2025",
                        "status": "Completed"
                    },
                    {
                        "profile": {
                            "first_name": "Ashmita",
                            "last_name": "Patle"
                        },
                        "amount": "200",
                        "product": {
                            "id": 1,
                            "product_name": "Partment X"
                        },
                        "date": "01-10-2025",
                        "status": "Completed"
                    },
                    {
                        "profile":{
                            "first_name": "Aditya",
                            "last_name": "Sonwane"
                            },
                        "amount": "200",
                        "product": {
                            "id": 1,
                            "product_name": "Partment X"
                        },
                        "date": "01-10-2025",
                        "status": "Completed"
                    }
                ]
        return data

    @classmethod
    def get_terms_and_condition(cls, user_id):
        data =  [
                    {
                        "title":"this offer is valid for partment gold member."
                    },
                    {
                        "title": "this offer is valid for partment gold member."
                    },
                    {
                        "title": "this offer is valid for partment gold member."
                    },
                    {
                        "title": "this offer is valid for partment gold member."
                    },
                ]
        return data


