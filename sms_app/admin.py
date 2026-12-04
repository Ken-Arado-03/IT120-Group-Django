from django.contrib import admin
from .models import SMSMessage


@admin.register(SMSMessage)
class SMSMessageAdmin(admin.ModelAdmin):
    list_display = ('recipient_number', 'status', 'provider_message_id', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('recipient_number', 'message_body', 'provider_message_id')
    readonly_fields = ('provider_message_id', 'created_at', 'updated_at')
    ordering = ('-created_at',)
