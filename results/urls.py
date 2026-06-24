from django.urls import path

from . import views

urlpatterns = [
    path("<int:attempt_id>/", views.result_detail, name="result_detail"),
]
