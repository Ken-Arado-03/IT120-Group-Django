from unittest.mock import Mock, patch

import requests
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import SMSMessage


class SendSMSViewTests(TestCase):
    """Tests for SMS composition, validation, TextBee integration, and error handling."""

    def test_get_send_sms_page(self):
        response = self.client.get(reverse('send_sms'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Compose SMS')

    def test_empty_inputs_fail_validation(self):
        response = self.client.post(reverse('send_sms'), {'phone_number': '', 'message': ''})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This field is required')
        self.assertEqual(SMSMessage.objects.count(), 0)

    def test_invalid_phone_format_fails_validation(self):
        response = self.client.post(
            reverse('send_sms'),
            {'phone_number': '09171234567', 'message': 'Test message'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Enter a valid phone number with country code')
        self.assertEqual(SMSMessage.objects.count(), 0)

    @override_settings(TEXTBEE_API_KEY='')
    def test_missing_api_key_shows_error_and_logs_failed(self):
        response = self.client.post(
            reverse('send_sms'),
            {'phone_number': '+639171234567', 'message': 'Hello'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'SMS service is not configured')
        msg = SMSMessage.objects.get()
        self.assertEqual(msg.status, 'failed')

    @override_settings(TEXTBEE_API_KEY='test-key', TEXTBEE_DEVICE_ID='dev-123')
    @patch('sms_app.views.requests.post')
    def test_successful_textbee_send(self, mock_post):
        mock_resp = Mock()
        mock_resp.ok = True
        mock_resp.status_code = 200
        mock_resp.content = b'{"data": {"success": true, "smsBatchId": "batch_001"}}'
        mock_resp.json.return_value = {'data': {'success': True, 'smsBatchId': 'batch_001'}}
        mock_post.return_value = mock_resp

        response = self.client.post(
            reverse('send_sms'),
            {'phone_number': '+639171234567', 'message': 'Hello TextBee!'},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'SMS submitted successfully')
        self.assertContains(response, 'batch_001')

        mock_post.assert_called_once()
        _, kwargs = mock_post.call_args
        self.assertEqual(kwargs['headers']['x-api-key'], 'test-key')
        self.assertEqual(kwargs['json']['recipients'], ['+639171234567'])
        self.assertEqual(kwargs['json']['message'], 'Hello TextBee!')
        self.assertEqual(kwargs['json']['deviceId'], 'dev-123')

        msg = SMSMessage.objects.get()
        self.assertEqual(msg.status, 'queued')
        self.assertEqual(msg.provider_message_id, 'batch_001')

    @override_settings(TEXTBEE_API_KEY='bad-key', TEXTBEE_DEVICE_ID='')
    @patch('sms_app.views.requests.post')
    def test_textbee_401_unauthorized(self, mock_post):
        mock_resp = Mock()
        mock_resp.ok = False
        mock_resp.status_code = 401
        mock_resp.json.return_value = {'message': 'Invalid API key'}
        mock_post.return_value = mock_resp

        response = self.client.post(
            reverse('send_sms'),
            {'phone_number': '+639171234567', 'message': 'Hello'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Authentication failed')
        self.assertNotContains(response, 'bad-key')
        self.assertEqual(SMSMessage.objects.get().status, 'failed')

    @override_settings(TEXTBEE_API_KEY='test-key', TEXTBEE_DEVICE_ID='')
    @patch('sms_app.views.requests.post', side_effect=requests.exceptions.ConnectionError())
    def test_network_connection_error(self, mock_post):
        response = self.client.post(
            reverse('send_sms'),
            {'phone_number': '+639171234567', 'message': 'Hello'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Unable to connect to TextBee')
        self.assertEqual(SMSMessage.objects.get().status, 'failed')

    def test_message_history_view(self):
        SMSMessage.objects.create(
            recipient_number='+639171234567',
            message_body='History test',
            status='queued',
            provider_message_id='batch_999',
        )
        response = self.client.get(reverse('message_history'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '+639171234567')
        self.assertContains(response, 'History test')
