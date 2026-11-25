from django.urls import path
from .views import HealthView
from .views import LoginView
from .views import ProductListView

urlpatterns = [
    path('health', HealthView.as_view()),
    path('login', LoginView.as_view()),
    path('products', ProductListView.as_view()),
]
