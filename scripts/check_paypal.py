import os
import django
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from subscriptions import paypal_utils

print("Testing get_access_token...")
try:
    token = paypal_utils.get_access_token()
    print(f"Success! Token: {token[:10]}...")
except Exception as e:
    print(f"Error getting token: {e}")

# We can't easily test create_subscription without a valid plan ID and user, 
# but if token works, the SDK issue is resolved.
