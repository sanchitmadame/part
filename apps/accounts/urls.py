from django.urls import path, include

# Import URL patterns from modular files
from apps.accounts.urls.main import urlpatterns as new_urlpatterns

app_name = "accounts"

# Use our new modular URL patterns
urlpatterns = new_urlpatterns