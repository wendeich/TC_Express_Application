from django.urls import path
from .views import HealthView, LoginView, ProductListView, TCGDexSearchView, ImportCardView, AddCardProductView

urlpatterns = [
    path('health', HealthView.as_view()),
    path('login', LoginView.as_view()),
    path('products', ProductListView.as_view()),
    path('tcgdex/search', TCGDexSearchView.as_view()),
    path('cards/import', ImportCardView.as_view()),
    path('products/cards', AddCardProductView.as_view()),
]
