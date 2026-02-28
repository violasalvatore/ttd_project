# check_email.py
import os
import django
from django.core.mail import send_mail

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ttd.settings')
django.setup()

try:
    send_mail(
        'Test Email',
        'This is a test email from Django.',
        'kimk64550@gmail.com',
        ['kimk64550@gmail.com'],
        fail_silently=False,
    )
    print("Email sent successfully!")
except Exception as e:
    print(f"Error: {e}")