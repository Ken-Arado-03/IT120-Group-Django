import re
from django import forms


class SMSForm(forms.Form):
    """Form for composing and sending an SMS message."""

    phone_number = forms.CharField(
        max_length=20,
        label='Recipient Phone Number',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+639XXXXXXXXX',
            'id': 'phone_number',
        }),
        help_text='Enter the full phone number with country code (e.g., +639171234567).',
    )

    message = forms.CharField(
        max_length=1600,
        label='Message',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Type your message here...',
            'rows': 5,
            'id': 'message',
        }),
        help_text='Maximum 1600 characters.',
    )

    def clean_phone_number(self):
        """Validate the phone number format."""
        phone = self.cleaned_data.get('phone_number', '').strip()

        if not phone:
            raise forms.ValidationError('Phone number is required.')

        # Must start with + and contain only digits after that
        pattern = r'^\+[1-9]\d{6,14}$'
        if not re.match(pattern, phone):
            raise forms.ValidationError(
                'Enter a valid phone number with country code (e.g., +639171234567). '
                'It must start with "+" followed by 7-15 digits.'
            )

        return phone

    def clean_message(self):
        """Validate the message body."""
        msg = self.cleaned_data.get('message', '').strip()

        if not msg:
            raise forms.ValidationError('Message body cannot be empty.')

        return msg
