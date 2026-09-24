"""
ASGI config for online_casino project.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'online_casino.settings')

application = get_asgi_application()