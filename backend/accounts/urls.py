from django.urls import path
from . import views, transfer_views, team_views, business_views
urlpatterns = [
    path("team/", team_views.team_members, name="team-members"),
    path("business-settings/", business_views.business_settings, name="business-settings"),
    path("register/", views.register), path("verify-email/", views.verify_email),
    path("login/", views.login), path("logout/", views.logout),
    path("password-reset/", views.password_reset_request),
    path("password-reset-confirm/", views.password_reset_confirm),
    path("import-local-data/", transfer_views.import_local_data, name="import-local-data"),
]
