import os
import stripe
import paypalrestsdk
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def setup_stripe():
    print("Setting up Stripe...")
    stripe.api_key = os.getenv('STRIPE_SECRET_KEY')
    
    try:
        # 1. Create Product
        product = stripe.Product.create(
            name='TaskFlow Pro',
            description='Pro subscription for TaskFlow',
        )
        print(f"Created Stripe Product: {product.id}")

        # 2. Create Price
        price = stripe.Price.create(
            unit_amount=1000,  # $10.00
            currency='usd',
            recurring={'interval': 'month'},
            product=product.id,
        )
        print(f"Created Stripe Price: {price.id}")
        return price.id
    except Exception as e:
        print(f"Error setting up Stripe: {e}")
        return None

def setup_paypal():
    print("\nSetting up PayPal...")
    paypalrestsdk.configure({
        "mode": os.getenv('PAYPAL_MODE', 'sandbox'),
        "client_id": os.getenv('PAYPAL_CLIENT_ID'),
        "client_secret": os.getenv('PAYPAL_CLIENT_SECRET')
    })

    billing_plan_attributes = {
        "name": "TaskFlow Pro Plan",
        "description": "Pro subscription for TaskFlow",
        "type": "INFINITE",
        "payment_definitions": [
            {
                "name": "Regular Payments",
                "type": "REGULAR",
                "frequency": "MONTH",
                "frequency_interval": "1",
                "amount": {
                    "value": "10.00",
                    "currency": "USD"
                },
                "cycles": "0"
            }
        ],
        "merchant_preferences": {
            "return_url": os.getenv('FRONTEND_URL', 'http://localhost:3000') + "/pricing/success",
            "cancel_url": os.getenv('FRONTEND_URL', 'http://localhost:3000') + "/pricing/cancel",
            "auto_bill_amount": "YES",
            "initial_fail_amount_action": "CONTINUE",
            "max_fail_attempts": "0"
        }
    }

    try:
        plan = paypalrestsdk.BillingPlan(billing_plan_attributes)
        if plan.create():
            print(f"Created PayPal Plan: {plan.id}")
            
            # Activate the plan
            patch = {"op": "replace", "path": "/", "value": {"state": "ACTIVE"}}
            if plan.update(patch):
                print(f"Activated PayPal Plan: {plan.id}")
                return plan.id
            else:
                print(f"Error activating PayPal plan: {plan.error}")
                return None
        else:
            print(f"Error creating PayPal plan: {plan.error}")
            return None
    except Exception as e:
        print(f"Error setting up PayPal: {e}")
        return None

def update_env_file(stripe_price_id, paypal_plan_id):
    if not stripe_price_id and not paypal_plan_id:
        print("\nNo IDs generated. Skipping .env update.")
        return

    env_path = '.env'
    with open(env_path, 'r') as f:
        lines = f.readlines()

    new_lines = []
    stripe_updated = False
    paypal_updated = False

    for line in lines:
        if line.startswith('STRIPE_PRICE_ID_PRO='):
            if stripe_price_id:
                new_lines.append(f'STRIPE_PRICE_ID_PRO={stripe_price_id}\n')
                stripe_updated = True
            else:
                new_lines.append(line)
        elif line.startswith('PAYPAL_PLAN_ID_PRO='):
            if paypal_plan_id:
                new_lines.append(f'PAYPAL_PLAN_ID_PRO={paypal_plan_id}\n')
                paypal_updated = True
            else:
                new_lines.append(line)
        else:
            new_lines.append(line)

    # If keys didn't exist, append them (though they should exist based on previous file read)
    if stripe_price_id and not stripe_updated:
        new_lines.append(f'STRIPE_PRICE_ID_PRO={stripe_price_id}\n')
    if paypal_plan_id and not paypal_updated:
        new_lines.append(f'PAYPAL_PLAN_ID_PRO={paypal_plan_id}\n')

    with open(env_path, 'w') as f:
        f.writelines(new_lines)
    
    print("\nUpdated .env file with new IDs.")

if __name__ == "__main__":
    stripe_id = setup_stripe()
    paypal_id = setup_paypal()
    
    update_env_file(stripe_id, paypal_id)
