import requests
import base64
from django.conf import settings

def get_access_token():
    """Get PayPal access token."""
    url = "https://api-m.sandbox.paypal.com/v1/oauth2/token" if settings.PAYPAL_MODE == "sandbox" else "https://api-m.paypal.com/v1/oauth2/token"
    
    headers = {
        "Accept": "application/json",
        "Accept-Language": "en_US",
    }
    
    data = {
        "grant_type": "client_credentials"
    }
    
    try:
        response = requests.post(
            url, 
            headers=headers, 
            data=data, 
            auth=(settings.PAYPAL_CLIENT_ID, settings.PAYPAL_CLIENT_SECRET)
        )
        response.raise_for_status()
        return response.json()['access_token']
    except Exception as e:
        raise Exception(f"Failed to get PayPal access token: {str(e)}")

def create_subscription(plan, user, return_url, cancel_url):
    """Create a PayPal subscription."""
    base_url = "https://api-m.sandbox.paypal.com" if settings.PAYPAL_MODE == "sandbox" else "https://api-m.paypal.com"
    url = f"{base_url}/v1/billing/subscriptions"
    
    try:
        access_token = get_access_token()
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        payload = {
            "plan_id": plan.paypal_plan_id,
            "subscriber": {
                "email_address": user.email
            },
            "application_context": {
                "return_url": return_url,
                "cancel_url": cancel_url,
                "user_action": "SUBSCRIBE_NOW"
            }
        }
        
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        
        # Wrap response in a simple object to match previous interface
        class SubscriptionWrapper:
            def __init__(self, data):
                self.id = data['id']
                self.links = [LinkWrapper(l) for l in data['links']]
                
        class LinkWrapper:
            def __init__(self, data):
                self.rel = data['rel']
                self.href = data['href']
                
        return SubscriptionWrapper(response.json())
        
    except Exception as e:
        raise Exception(f"PayPal error: {str(e)}")

def cancel_subscription(subscription_id):
    """Cancel a PayPal subscription."""
    base_url = "https://api-m.sandbox.paypal.com" if settings.PAYPAL_MODE == "sandbox" else "https://api-m.paypal.com"
    url = f"{base_url}/v1/billing/subscriptions/{subscription_id}/cancel"
    
    try:
        access_token = get_access_token()
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "reason": "User requested cancellation"
        }
        
        response = requests.post(url, headers=headers, json=payload)
        # 204 No Content is success
        if response.status_code != 204:
            response.raise_for_status()
            
        return True
    except Exception as e:
        raise Exception(f"PayPal error: {str(e)}")

def get_subscription(subscription_id):
    """Retrieve PayPal subscription details."""
    base_url = "https://api-m.sandbox.paypal.com" if settings.PAYPAL_MODE == "sandbox" else "https://api-m.paypal.com"
    url = f"{base_url}/v1/billing/subscriptions/{subscription_id}"
    
    try:
        access_token = get_access_token()
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"PayPal error: {str(e)}")
