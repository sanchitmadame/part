from django.urls import path
from apps.profiles.views.persona import PersonaDetailView, PersonaListView

urlpatterns = [
    path("personas/", PersonaListView.as_view(), name="persona-list"),
    path("personas/<uuid:pk>/", PersonaDetailView.as_view(), name="persona-detail"),
]
