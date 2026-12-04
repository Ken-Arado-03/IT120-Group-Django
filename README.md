# SMS Sender — Django Web Application

A Django web application that allows users to send SMS messages through the **TextBee (`textbee.dev`)** SMS gateway API. Built as a group assignment for **IT 120 – Integrative Programming and Technologies**.

## Group Members and Responsibilities

| Member | Responsibility |
|--------|---------------|
| Member 1 | Django project setup, views, URLs, and application logic |
| Member 2 | User interface, forms, validation, and user feedback |
| Member 3 | SMS provider integration, testing, documentation, and demonstration |

## Main Features

- **SMS Composition Form** — Enter a recipient phone number and compose a message.
- **TextBee API Integration** — Sends SMS messages via the TextBee REST gateway (`POST /api/v1/gateway/send-sms`).
- **Input Validation** — Validates E.164 phone number format and non-empty message content.
- **Error Handling** — Handles missing/invalid API keys, disabled gateway devices, network timeouts, and provider errors with user-friendly messages.
- **Message History** — View all previously sent messages with status tracking.
- **Character Counter** — Live character count with color-coded warnings.
- **Message Preview** — Real-time preview of the message before sending.
- **Responsive UI** — Clean Bootstrap 5 interface that works on all devices.

## Technologies and Dependencies

- **Python 3.10+**
- **Django 6.1** — Web framework
- **Requests** — HTTP client for TextBee REST API calls
- **python-dotenv** — Environment variable management
- **Bootstrap 5** — Front-end CSS framework (via CDN)
- **SQLite** — Database for message history

## Installation and Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd sms_project
```

### 2. Create and Activate a Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the SMS Provider (TextBee)

1. Create an account at [https://textbee.dev/](https://textbee.dev/) and verify your email.
2. Install the **TextBee Android app** on your phone, link it to your account, and turn **Gateway Enabled** on.
3. From your [TextBee Dashboard](https://textbee.dev/dashboard), generate an **API Key** (and optionally copy your **Device ID**).
4. Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```env
TEXTBEE_API_KEY=your_actual_api_key_here
TEXTBEE_DEVICE_ID=your_device_id_here_or_leave_blank
```

> ⚠️ **Never commit the `.env` file to GitHub.** It is excluded via `.gitignore`.

### 5. Apply Database Migrations

```bash
python manage.py migrate
```

### 6. Run the Development Server

```bash
python manage.py runserver
```

Open your browser to [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## Usage

1. Navigate to the **Send SMS** page.
2. Enter the recipient's phone number with country code (e.g., `+639171234567`).
3. Compose your message (watch the live character counter and preview).
4. Click **Send SMS**.
5. View the result — a success or error message will be displayed.
6. Check **Message History** to see all sent messages and their statuses.

## Testing Procedures and Results

Run the automated test suite:

```bash
python manage.py test
```

| Test Case | Expected Result | Status |
|-----------|----------------|--------|
| Valid phone number and message | SMS queued via TextBee, batch ID & success message shown | ✅ |
| Empty phone number | Form validation error displayed | ✅ |
| Empty message | Form validation error displayed | ✅ |
| Invalid phone number format | Validation error with helpful message | ✅ |
| Missing or invalid TextBee API key | Error message without exposing credentials | ✅ |
| No enabled Android device (HTTP 400) | User-friendly message to enable TextBee gateway | ✅ |
| Network / timeout error | Understandable failure message | ✅ |

## Known Limitations

- **Android Gateway Dependency**: TextBee sends SMS through your linked Android phone, so the phone must stay online with the TextBee gateway enabled and sufficient SMS load/plan.
- **Delivery Status**: A `queued` status means TextBee accepted the request for processing by your gateway device, not that it was delivered to the recipient's handset.
- **No Real-Time Status Polling**: Message status is recorded at submission time and is not polled automatically afterward.

## Project Structure

```
sms_project/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── sms_project/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
└── sms_app/              # Main SMS application
    ├── models.py          # SMSMessage model
    ├── forms.py           # SMSForm with validation
    ├── views.py           # send_sms and message_history views
    ├── urls.py            # URL routing
    ├── admin.py           # Admin registration
    ├── tests.py           # Automated unit tests
    └── templates/
        └── sms_app/
            ├── base.html            # Base template with navbar
            ├── send_sms.html        # SMS composition form
            └── message_history.html # Message history table
```
