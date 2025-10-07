from django.urls import path

from apps.forex.views.daily_exchange_rate import DailyExchangeRateView
from apps.forex.views.forex import ForexRateAPIView

urlpatterns = [
    path("forex/", ForexRateAPIView.as_view()),
    path("dailyexchangerate/", DailyExchangeRateView.as_view()),
]
