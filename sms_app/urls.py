from django.urls import path
from . import views

urlpatterns = [
    path('', views.send_sms, name='send_sms'),
    path('history/', views.message_history, name='message_history'),
]
