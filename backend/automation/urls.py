from django.urls import path
from . import views

urlpatterns = [
    path("workflows/", views.workflows, name="automation-workflows"),
    path("workflows/<int:workflow_id>/", views.workflow_detail, name="automation-workflow-detail"),
    path("workflows/<int:workflow_id>/run/", views.run_workflow, name="automation-workflow-run"),
    path("reviews/", views.reviews, name="automation-reviews"),
    path("reviews/<int:review_id>/complete/", views.complete_review, name="automation-review-complete"),
]
