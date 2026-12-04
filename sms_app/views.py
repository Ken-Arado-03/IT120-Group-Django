import logging

import requests
from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import SMSForm
from .models import SMSMessage

logger = logging.getLogger(__name__)

PLACEHOLDER_KEYS = {'', 'your_textbee_api_key_here'}


def _extract_error_detail(response):
    """Extract a readable error message from a TextBee API response."""
    try:
        payload = response.json()
    except ValueError:
        return response.text.strip() or f'HTTP {response.status_code}'

    if isinstance(payload, dict):
        return (
            payload.get('message')
            or payload.get('error')
            or (payload.get('data', {}).get('message') if isinstance(payload.get('data'), dict) else None)
            or f'HTTP {response.status_code}'
        )
    return f'HTTP {response.status_code}'


def _friendly_api_error(status_code, detail):
    """Map TextBee HTTP errors to safe, understandable user messages."""
    lower = detail.lower()
    if status_code in (401, 403):
        return 'Authentication failed. Please check your TextBee API key in the .env file.'
    if status_code == 400:
        if 'no enabled device' in lower or 'device does not exist' in lower:
            return (
                'No active TextBee device was found. Please open the TextBee app on your '
                'Android device, enable the gateway, or verify TEXTBEE_DEVICE_ID.'
            )
        if 'verify your email' in lower:
            return 'Please verify your TextBee account email before sending SMS.'
        return f'Invalid SMS request rejected by TextBee: {detail}'
    if status_code == 429:
        return 'Rate limit exceeded on TextBee API. Please wait a moment and try again.'
    return f'SMS provider error (HTTP {status_code}): {detail}'


def send_sms(request):
    """View to display the SMS form and handle sending via TextBee."""

    if request.method == 'POST':
        form = SMSForm(request.POST)

        if form.is_valid():
            phone_number = form.cleaned_data['phone_number']
            message_body = form.cleaned_data['message']
            api_key = (settings.TEXTBEE_API_KEY or '').strip()

            if api_key in PLACEHOLDER_KEYS:
                messages.error(
                    request,
                    'SMS service is not configured. Please set TEXTBEE_API_KEY in the .env file.'
                )
                SMSMessage.objects.create(
                    recipient_number=phone_number,
                    message_body=message_body,
                    status='failed',
                    error_message='TextBee API key not configured.',
                )
                return render(request, 'sms_app/send_sms.html', {'form': form})

            endpoint = f'{settings.TEXTBEE_BASE_URL}/api/v1/gateway/send-sms'
            headers = {
                'Content-Type': 'application/json',
                'x-api-key': api_key,
            }
            payload = {
                'recipients': [phone_number],
                'message': message_body,
            }
            if settings.TEXTBEE_DEVICE_ID:
                payload['deviceId'] = settings.TEXTBEE_DEVICE_ID.strip()

            try:
                response = requests.post(endpoint, json=payload, headers=headers, timeout=15)

                if not response.ok:
                    detail = _extract_error_detail(response)
                    logger.error('TextBee API error (%s): %s', response.status_code, detail)
                    user_error = _friendly_api_error(response.status_code, detail)
                    messages.error(request, user_error)
                    SMSMessage.objects.create(
                        recipient_number=phone_number,
                        message_body=message_body,
                        status='failed',
                        error_message=detail,
                    )
                    return render(request, 'sms_app/send_sms.html', {'form': form})

                body = response.json() if response.content else {}
                data = body.get('data', body) if isinstance(body, dict) else {}

                if isinstance(data, dict) and data.get('success') is False:
                    detail = data.get('message') or 'TextBee rejected the SMS request.'
                    messages.error(request, f'SMS submission failed: {detail}')
                    SMSMessage.objects.create(
                        recipient_number=phone_number,
                        message_body=message_body,
                        status='failed',
                        error_message=detail,
                    )
                    return render(request, 'sms_app/send_sms.html', {'form': form})

                batch_id = data.get('smsBatchId', '') if isinstance(data, dict) else ''
                SMSMessage.objects.create(
                    recipient_number=phone_number,
                    message_body=message_body,
                    status='queued',
                    provider_message_id=batch_id,
                )

                batch_info = f'Batch ID: {batch_id}, ' if batch_id else ''
                messages.success(
                    request,
                    f'SMS submitted successfully to {phone_number}! '
                    f'({batch_info}Status: queued). '
                    f'Note: "queued" means TextBee accepted the request for your gateway device, '
                    f'not necessarily delivered to the recipient handset yet.'
                )
                return redirect('send_sms')

            except requests.exceptions.Timeout:
                logger.error('Timeout connecting to TextBee API')
                messages.error(
                    request,
                    'The request to TextBee timed out. Please check your connection and try again.'
                )
                SMSMessage.objects.create(
                    recipient_number=phone_number,
                    message_body=message_body,
                    status='failed',
                    error_message='Request to TextBee API timed out.',
                )

            except requests.exceptions.ConnectionError:
                logger.error('Connection error reaching TextBee API')
                messages.error(
                    request,
                    'Unable to connect to TextBee. Please check your internet connection and try again.'
                )
                SMSMessage.objects.create(
                    recipient_number=phone_number,
                    message_body=message_body,
                    status='failed',
                    error_message='Network connection error while reaching TextBee API.',
                )

            except requests.exceptions.RequestException as exc:
                logger.error('HTTP error calling TextBee API: %s', exc)
                messages.error(
                    request,
                    'A network error occurred while communicating with TextBee. Please try again.'
                )
                SMSMessage.objects.create(
                    recipient_number=phone_number,
                    message_body=message_body,
                    status='failed',
                    error_message=str(exc),
                )

            except Exception as exc:
                logger.error('Unexpected error sending SMS: %s', exc)
                messages.error(
                    request,
                    'An unexpected error occurred while sending the SMS. Please try again.'
                )
                SMSMessage.objects.create(
                    recipient_number=phone_number,
                    message_body=message_body,
                    status='failed',
                    error_message=str(exc),
                )
    else:
        form = SMSForm()

    return render(request, 'sms_app/send_sms.html', {'form': form})


def message_history(request):
    """View to display the history of sent SMS messages."""
    sms_messages = SMSMessage.objects.all()
    return render(request, 'sms_app/message_history.html', {'sms_messages': sms_messages})
