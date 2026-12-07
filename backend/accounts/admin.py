from django.contrib import admin
from .models import AccountProfile

@admin.register(AccountProfile)
class AccountProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'email_verified', 'created_at')
    list_filter = ('email_verified',)
    search_fields = ('user__email', 'user__username')
