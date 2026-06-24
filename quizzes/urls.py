from django.urls import path

from . import views

urlpatterns = [
    path("start/<slug:test_slug>/", views.start_test, name="start_test"),
    path("attempt/<int:attempt_id>/", views.take_test, name="take_test"),
    path("attempt/<int:attempt_id>/save/", views.save_answer, name="save_answer"),
    path("attempt/<int:attempt_id>/mark/", views.mark_review, name="mark_review"),
    path("attempt/<int:attempt_id>/submit/", views.submit_test, name="submit_test"),
    path("attempt/<int:attempt_id>/integrity/", views.log_integrity_event, name="log_integrity"),
]
