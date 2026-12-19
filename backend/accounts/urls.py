from django.urls import path
from . import views, transfer_views, team_views, business_views, notification_views
urlpatterns = [
    path("notifications/", notification_views.notifications, name="business-notifications"),
    path("team/", team_views.team_members, name="team-members"),
    path("team/assignments/", team_views.manager_assignments, name="manager-assignments"),
    path("team/<int:membership_id>/status/", team_views.set_member_status, name="team-member-status"),
    path("team/<int:membership_id>/set-password/", team_views.set_member_password, name="team-member-set-password"),
    path("team/<int:membership_id>/permissions/", team_views.set_member_module_permissions, name="team-member-permissions"),
    path("audit-logs/", team_views.audit_logs, name="audit-logs"),
    path("business-settings/", business_views.business_settings, name="business-settings"),
    path("register/", views.register), path("resend-verification/", views.resend_verification_email), path("verify-email/", views.verify_email),
    path("login/", views.login), path("logout/", views.logout),
    path("change-password/", views.change_password, name="change-password"),
    path("password-reset/", views.password_reset_request),
    path("password-reset-confirm/", views.password_reset_confirm),
    path("import-local-data/", transfer_views.import_local_data, name="import-local-data"),
]
