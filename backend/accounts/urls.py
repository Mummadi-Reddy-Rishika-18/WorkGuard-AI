
from django.urls import path
from . import views
from . import transfer_views
from . import team_views
from . import workspace_views

urlpatterns = [
    path("team/", team_views.team_members, name="team-members"),
    path("workspace/", workspace_views.workspace_settings, name="workspace-settings"),
    path("register/", views.register),
    path("verify-email/", views.verify_email),
    path("login/", views.login),
    path("logout/", views.logout),
    path("password-reset/", views.password_reset_request),
    path("password-reset-confirm/", views.password_reset_confirm),

    path(
        "import-local-data/",
        transfer_views.import_local_data,
        name="import-local-data",
    ),
]
