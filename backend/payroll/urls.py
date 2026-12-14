
from django.urls import path
from . import views

urlpatterns = [
    path('', views.payroll_list, name='payroll_list'),
    path('my/', views.my_payroll_list, name='my_payroll_list'),
    path('create/', views.payroll_create, name='payroll_create'),
    path('update/<int:payroll_id>/', views.payroll_update, name='payroll_update'),
    path('mark-paid/<int:payroll_id>/', views.payroll_mark_paid, name='payroll_mark_paid'),
    path('delete/<int:payroll_id>/', views.payroll_delete, name='payroll_delete'),
    path('salary-slip/<int:payroll_id>/', views.payroll_salary_slip, name='payroll_salary_slip'),
]
