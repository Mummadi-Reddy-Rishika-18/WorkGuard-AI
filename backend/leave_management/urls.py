
from django.urls import path
from . import views


urlpatterns = [
    path('', views.leave_list, name='leave_list'),

    path(
        'create/',
        views.leave_create,
        name='leave_create'
    ),

    path(
        'update/<int:pk>/',
        views.leave_update,
        name='leave_update'
    ),

    path(
        'status/<int:pk>/',
        views.leave_update_status,
        name='leave_update_status'
    ),

    path(
        'delete/<int:pk>/',
        views.leave_delete,
        name='leave_delete'
    ),
]
