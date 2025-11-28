import os
import paypalrestsdk
from dotenv import load_dotenv

load_dotenv()

paypalrestsdk.configure({
    "mode": os.getenv('PAYPAL_MODE', 'sandbox'),
    "client_id": os.getenv('PAYPAL_CLIENT_ID'),
    "client_secret": os.getenv('PAYPAL_CLIENT_SECRET')
})

plan_id = "P-8VN969518D173810LZBBVWOI"
print(f"Attempting to activate plan: {plan_id}")

try:
    plan = paypalrestsdk.BillingPlan.find(plan_id)
    print(f"Plan found: {plan.name}, State: {plan.state}")
    
    if plan.state != 'ACTIVE':
        patch = [{"op": "replace", "path": "/", "value": {"state": "ACTIVE"}}]
        if plan.replace(patch):
            print("Plan activated successfully!")
        else:
            print(f"Failed to activate plan: {plan.error}")
    else:
        print("Plan is already active.")

except Exception as e:
    print(f"Error: {e}")
