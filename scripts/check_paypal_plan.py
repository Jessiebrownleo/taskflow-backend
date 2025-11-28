import os
import django
import requests
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from subscriptions import paypal_utils

def check_plan():
    plan_id = settings.PAYPAL_PLAN_ID_PRO
    print(f"Checking Plan ID: {plan_id}")
    
    try:
        access_token = paypal_utils.get_access_token()
        print("Got access token.")
        
        base_url = "https://api-m.sandbox.paypal.com" if settings.PAYPAL_MODE == "sandbox" else "https://api-m.paypal.com"
        url = f"{base_url}/v1/billing/plans/{plan_id}"
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers)
        print(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("Plan found!")
            print(response.json())
        else:
            print("Plan NOT found or error occurred.")
            print(response.text)
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_plan()
