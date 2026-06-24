from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("exams/<slug:category_slug>/", views.category_landing, name="category_landing"),
    path("exams/<slug:category_slug>/<slug:exam_slug>/", views.exam_dashboard, name="exam_dashboard"),
    path("exams/<slug:category_slug>/<slug:exam_slug>/practice/", views.practice_list, name="practice_list"),
    path("exams/<slug:category_slug>/<slug:exam_slug>/mock/", views.mock_list, name="mock_list"),
]
