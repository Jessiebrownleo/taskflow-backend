import stripe
from django.conf import settings

stripe.api_key = settings.STRIPE_SECRET_KEY

def create_checkout_session(plan, user, success_url, cancel_url):
    """Create a Stripe checkout session for subscription."""
    try:
        session = stripe.checkout.Session.create(
            customer_email=user.email,
            payment_method_types=['card'],
            line_items=[{
                'price': plan.stripe_price_id,
                'quantity': 1,
            }],
            mode='subscription',
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                'user_id': user.id,
                'plan_slug': plan.slug,
            }
        )
        return session
    except stripe.error.StripeError as e:
        raise Exception(f"Stripe error: {str(e)}")

def cancel_subscription(subscription_id):
    """Cancel a Stripe subscription."""
    try:
        return stripe.Subscription.delete(subscription_id)
    except stripe.error.StripeError as e:
        raise Exception(f"Stripe error: {str(e)}")

def get_subscription(subscription_id):
    """Retrieve Stripe subscription details."""
    try:
        return stripe.Subscription.retrieve(subscription_id)
    except stripe.error.StripeError as e:
        raise Exception(f"Stripe error: {str(e)}")
