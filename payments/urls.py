# payments/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('checkout/<slug:test_slug>/', views.checkout, name='payment_checkout'),
    path('verify/', views.verify_payment, name='payment_verify'),
]
