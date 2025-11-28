from django.urls import path
from .views import (
    PlanListView, SubscribeView, CurrentSubscriptionView,
    StripeCheckoutView, StripeWebhookView,
    PayPalCheckoutView, PayPalWebhookView,
    CancelSubscriptionView
)

urlpatterns = [
    path('plans/', PlanListView.as_view(), name='plan_list'),
    path('subscribe/', SubscribeView.as_view(), name='subscribe'),  # Keep for backward compatibility
    path('me/', CurrentSubscriptionView.as_view(), name='current_subscription'),
    
    # Stripe endpoints
    path('stripe/checkout/', StripeCheckoutView.as_view(), name='stripe_checkout'),
    path('stripe/webhook/', StripeWebhookView.as_view(), name='stripe_webhook'),
    
    # PayPal endpoints
    path('paypal/checkout/', PayPalCheckoutView.as_view(), name='paypal_checkout'),
    path('paypal/webhook/', PayPalWebhookView.as_view(), name='paypal_webhook'),
    
    # Cancel subscription
    path('cancel/', CancelSubscriptionView.as_view(), name='cancel_subscription'),
]
