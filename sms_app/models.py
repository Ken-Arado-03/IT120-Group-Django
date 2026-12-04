from django.db import models


class SMSMessage(models.Model):
    """Model to store SMS message history."""

    STATUS_CHOICES = [
        ('queued', 'Queued'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
        ('undelivered', 'Undelivered'),
    ]

    recipient_number = models.CharField(max_length=20)
    message_body = models.TextField(max_length=1600)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='queued')
    provider_message_id = models.CharField(max_length=100, blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'SMS Message'
        verbose_name_plural = 'SMS Messages'

    def __str__(self):
        return f"To: {self.recipient_number} | Status: {self.status} | {self.created_at:%Y-%m-%d %H:%M}"
