from django.urls import path
from .views import HealthView
from .views import LoginView

urlpatterns = [
    path('health', HealthView.as_view()),
    path('login', LoginView.as_view()),
]
