"""
WSGI config for online_casino project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'online_casino.settings')

application = get_wsgi_application()