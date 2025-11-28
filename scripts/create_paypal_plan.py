import requests
import json

# Credentials from your .env / previous script
CLIENT_ID = "AVRVbjTEEDc4pMHimcgWRrUtfz-Bb-mcNr9czL32roGSXH8oDGJ_mdtJXjNamOa3-Tn9ecdYKxMcAS8A"
CLIENT_SECRET = "EH359wd0hdScT6tclov4wCkvS5wSm7nbYvQXLzaEP9DOBTBJ4I6FtUtBsSDDFL_EMMEhEm55M_wfUfJm"
BASE_URL = "https://api-m.sandbox.paypal.com"

def get_token():
    url = f"{BASE_URL}/v1/oauth2/token"
    headers = {"Accept": "application/json", "Accept-Language": "en_US"}
    data = {"grant_type": "client_credentials"}
    response = requests.post(url, headers=headers, data=data, auth=(CLIENT_ID, CLIENT_SECRET))
    response.raise_for_status()
    return response.json()['access_token']

def create_product(token):
    url = f"{BASE_URL}/v1/catalogs/products"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }
    payload = {
        "name": "TaskFlow Pro",
        "description": "Premium subscription for TaskFlow",
        "type": "SERVICE",
        "category": "SOFTWARE",
    }
    response = requests.post(url, headers=headers, json=payload)
    if response.status_code == 201:
        product_id = response.json()['id']
        print(f"Created Product: {product_id}")
        return product_id
    else:
        print(f"Error creating product: {response.text}")
        return None

def create_plan(token, product_id):
    url = f"{BASE_URL}/v1/billing/plans"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }
    payload = {
        "product_id": product_id,
        "name": "Pro Plan",
        "description": "Monthly Pro Subscription",
        "status": "ACTIVE",
        "billing_cycles": [
            {
                "frequency": {
                    "interval_unit": "MONTH",
                    "interval_count": 1
                },
                "tenure_type": "REGULAR",
                "sequence": 1,
                "total_cycles": 0, # Infinite
                "pricing_scheme": {
                    "fixed_price": {
                        "value": "10.00",
                        "currency_code": "USD"
                    }
                }
            }
        ],
        "payment_preferences": {
            "auto_bill_outstanding": True,
            "setup_fee": {
                "value": "0",
                "currency_code": "USD"
            },
            "setup_fee_failure_action": "CONTINUE",
            "payment_failure_threshold": 3
        }
    }
    response = requests.post(url, headers=headers, json=payload)
    if response.status_code == 201:
        plan_id = response.json()['id']
        print(f"Created Plan: {plan_id}")
        return plan_id
    else:
        print(f"Error creating plan: {response.text}")
        return None

if __name__ == "__main__":
    try:
        print("Getting token...")
        token = get_token()
        print("Creating product...")
        product_id = create_product(token)
        if product_id:
            print("Creating plan...")
            plan_id = create_plan(token, product_id)
            if plan_id:
                print(f"\nSUCCESS! New Plan ID: {plan_id}")
    except Exception as e:
        print(f"Failed: {e}")
