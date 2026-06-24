# typing/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.typing_test_view, name='typing_test'),
    path('save/', views.save_result, name='typing_save'),
    path('history/', views.history, name='typing_history'),
]
