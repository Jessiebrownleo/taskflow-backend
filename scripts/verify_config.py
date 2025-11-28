import os
import django
from django.conf import settings

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from subscriptions.models import get_plans, PlanType

plans = get_plans()
pro_plan = plans[PlanType.PRO]

print(f"Stripe Price ID: {pro_plan.stripe_price_id}")
print(f"PayPal Plan ID: {pro_plan.paypal_plan_id}")

if pro_plan.stripe_price_id == 'price_1SYHIg3K3FUlHWe6UXESlsJ6' and pro_plan.paypal_plan_id == 'P-8VN969518D173810LZBBVWOI':
    print("SUCCESS: IDs match .env values.")
else:
    print("FAILURE: IDs do not match.")
