#!/usr/bin/env python
"""Get JWT token for API authentication"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

User = get_user_model()

# Get or create superuser
user = User.objects.filter(username='admin').first()
if not user:
    print("Error: No admin user found. Create one with: python manage.py createsuperuser")
else:
    # Generate token
    refresh = RefreshToken.for_user(user)
    
    print("\n" + "="*70)
    print("  JWT TOKEN FOR API AUTHENTICATION")
    print("="*70 + "\n")
    print(f"User: {user.username}")
    print(f"\nAccess Token (short-lived, ~5 minutes):")
    print(f"{str(refresh.access_token)}\n")
    print(f"Refresh Token (long-lived, can refresh access token):")
    print(f"{str(refresh)}\n")
    print("="*70)
    print("\nHow to use:")
    print("\ncurl -X POST http://localhost:8000/api/workflow/initiate/ \\")
    print("  -H 'Content-Type: application/json' \\")
    print("  -H 'Authorization: Bearer <YOUR_ACCESS_TOKEN>' \\")
    print("  -d '{\"document_id\": 1}'")
    print("\n" + "="*70 + "\n")
