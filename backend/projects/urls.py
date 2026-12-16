from django.urls import path
from . import views

urlpatterns = [path("", views.project_list, name="projects-list"), path("<int:project_id>/", views.project_detail, name="projects-detail")]
