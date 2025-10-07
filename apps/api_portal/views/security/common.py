from rest_framework.throttling import UserRateThrottle


class SecurityRateThrottle(UserRateThrottle):
    rate = '10/minute'
    scope = 'security_operations' 