from django.urls import path
from .views import (
    HealthView, 
    LoginView, 
    PendingTradesView, 
    ProductListView, 
    TCGDexSearchView, 
    ImportCardView, 
    AddCardProductView, 
    TradeApproveView, 
    TradeCompleteView, 
    TradeCreateView, 
    TradeRejectView, 
    TradeValuationView
)

urlpatterns = [
    path('health', HealthView.as_view()),
    path('login', LoginView.as_view()),
    path('products', ProductListView.as_view()),
    path('tcgdex/search', TCGDexSearchView.as_view()),
    path('cards/import', ImportCardView.as_view()),
    path('products/cards', AddCardProductView.as_view()),
    path('trades', TradeCreateView.as_view()),
    path('trades/pending', PendingTradesView.as_view()),
    path('trades/<int:transaction_id>/valuation', TradeValuationView.as_view()),
    path('trades/<int:transaction_id>/approve', TradeApproveView.as_view()),
    path('trades/<int:transaction_id>/reject', TradeRejectView.as_view()),
    path('trades/<int:transaction_id>/complete', TradeCompleteView.as_view()),
]
