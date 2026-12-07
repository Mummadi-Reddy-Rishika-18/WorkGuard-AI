
from django.contrib import admin
from django.utils.html import format_html
from .models import ComplianceDocument


@admin.register(ComplianceDocument)
class ComplianceDocumentAdmin(admin.ModelAdmin):

    list_display = (
        'employee',
        'document_name',
        'document_type',
        'expiry_date',
        'status',
        'view_document',
    )

    search_fields = (
        'employee__full_name',
        'employee__employee_id',
        'document_name',
    )

    list_filter = (
        'document_type',
        'status',
        'expiry_date',
    )

    ordering = ('expiry_date',)

    readonly_fields = ('status', 'view_document')

    def view_document(self, obj):
        if obj and obj.document_file:
            return format_html(
                '<a href="{}" target="_blank">View document</a>',
                obj.document_file.url
            )
        return "No document uploaded"

    view_document.short_description = "Uploaded file"
