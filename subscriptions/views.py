from rest_framework import generics, permissions, status, views
from rest_framework.response import Response
from django.utils import timezone
from django.conf import settings
from django.contrib.auth import get_user_model
from .models import UserSubscription, get_plans, PlanType
from .serializers import PlanSerializer, SubscribeSerializer, SubscriptionSerializer
from . import stripe_utils, paypal_utils
import stripe
import logging

logger = logging.getLogger(__name__)
User = get_user_model()

class PlanListView(views.APIView):
    permission_classes = (permissions.AllowAny,)

    def get(self, request):
        plans = list(get_plans().values())
        serializer = PlanSerializer(plans, many=True)
        return Response(serializer.data)

class SubscribeView(views.APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        serializer = SubscribeSerializer(data=request.data)
        if serializer.is_valid():
            plan_slug = serializer.data['plan_slug']
            payment_method = serializer.data['payment_method']
            payment_id = serializer.data['payment_id']

            try:
                plan = get_plans()[plan_slug]
            except KeyError:
                return Response({'error': 'Plan not found'}, status=status.HTTP_404_NOT_FOUND)

            # Mock Verification Logic
            # In production, we would call Stripe/PayPal API with payment_id to verify status.
            # Here we assume if payment_id is present, it's valid.
            
            user = request.user
            
            # Update or Create Subscription
            subscription, created = UserSubscription.objects.get_or_create(user=user)
            subscription.plan = plan.slug
            subscription.status = 'active'
            subscription.start_date = timezone.now()
            
            if payment_method == 'stripe':
                subscription.stripe_subscription_id = payment_id
            else:
                subscription.paypal_subscription_id = payment_id
            
            subscription.save()

            # Update User Pro Status
            if plan.slug == 'pro':
                user.is_pro = True
            else:
                user.is_pro = False
            user.save()

            return Response(SubscriptionSerializer(subscription).data, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CurrentSubscriptionView(generics.RetrieveAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = SubscriptionSerializer

    def get_object(self):
        return UserSubscription.objects.filter(user=self.request.user).first()

# Stripe Integration
class StripeCheckoutView(views.APIView):
    """Create a Stripe checkout session for subscription."""
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        plan_slug = request.data.get('plan_slug')
        
        try:
            plan = get_plans()[plan_slug]
        except KeyError:
            return Response({'error': 'Plan not found'}, status=status.HTTP_404_NOT_FOUND)
        
        if not plan.stripe_price_id:
            return Response({'error': 'Stripe not configured for this plan'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        success_url = f"{settings.FRONTEND_URL}/payment/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{settings.FRONTEND_URL}/payment/cancel"
        
        try:
            logger.info(f"Creating Stripe checkout for user {request.user.email}, plan {plan_slug}")
            session = stripe_utils.create_checkout_session(plan, request.user, success_url, cancel_url)
            return Response({
                'sessionId': session.id,
                'url': session.url
            }, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Stripe checkout failed: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class StripeWebhookView(views.APIView):
    """Handle Stripe webhook events."""
    permission_classes = (permissions.AllowAny,)
    
    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except ValueError as e:
            logger.error(f"Invalid Stripe webhook payload: {str(e)}")
            return Response(status=status.HTTP_400_BAD_REQUEST)
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid Stripe webhook signature: {str(e)}")
            return Response(status=status.HTTP_400_BAD_REQUEST)
        
        logger.info(f"Received Stripe webhook event: {event['type']}")
        
        # Handle checkout.session.completed
        if event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            handle_stripe_checkout_completed(session)
        
        # Handle customer.subscription.deleted
        elif event['type'] == 'customer.subscription.deleted':
            subscription = event['data']['object']
            handle_stripe_subscription_deleted(subscription)
        
        return Response(status=status.HTTP_200_OK)

def handle_stripe_checkout_completed(session):
    """Handle successful Stripe checkout."""
    try:
        user_id = session['metadata']['user_id']
        plan_slug = session['metadata']['plan_slug']
        subscription_id = session['subscription']
        
        logger.info(f"Processing Stripe checkout completion for user {user_id}")
        
        user = User.objects.get(id=user_id)
        plan = get_plans()[plan_slug]
        
        # Create or update subscription
        subscription, created = UserSubscription.objects.get_or_create(user=user)
        subscription.plan = plan.slug
        subscription.status = 'active'
        subscription.stripe_subscription_id = subscription_id
        subscription.start_date = timezone.now()
        
        # Set end_date: extend from current end_date if active, otherwise 1 month from now
        from dateutil.relativedelta import relativedelta
        if subscription.end_date and subscription.end_date > timezone.now():
            # Extend from current end_date
            subscription.end_date = subscription.end_date + relativedelta(months=1)
        else:
            # New subscription or expired: set to 1 month from now
            subscription.end_date = timezone.now() + relativedelta(months=1)
        
        subscription.save()
        
        # Update user pro status
        user.is_pro = (plan.slug == 'pro')
        user.save()
        
        logger.info(f"Stripe subscription activated for user {user.email}")
    except Exception as e:
        logger.error(f"Error handling Stripe checkout: {str(e)}")

def handle_stripe_subscription_deleted(subscription):
    """Handle Stripe subscription cancellation."""
    try:
        user_sub = UserSubscription.objects.get(stripe_subscription_id=subscription['id'])
        user_sub.status = 'canceled'
        user_sub.end_date = timezone.now()
        user_sub.save()
        
        user = user_sub.user
        user.is_pro = False
        user.save()
        
        logger.info(f"Stripe subscription canceled for user {user.email}")
    except UserSubscription.DoesNotExist:
        logger.warning(f"Subscription not found for Stripe ID: {subscription['id']}")

# PayPal Integration
class PayPalCheckoutView(views.APIView):
    """Create a PayPal subscription."""
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        plan_slug = request.data.get('plan_slug')
        
        try:
            plan = get_plans()[plan_slug]
        except KeyError:
            return Response({'error': 'Plan not found'}, status=status.HTTP_404_NOT_FOUND)
        
        if not plan.paypal_plan_id:
            return Response({'error': 'PayPal not configured for this plan'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        return_url = f"{settings.FRONTEND_URL}/payment/paypal/success"
        cancel_url = f"{settings.FRONTEND_URL}/payment/cancel"
        
        try:
            logger.info(f"Creating PayPal subscription for user {request.user.email}, plan {plan_slug}")
            subscription = paypal_utils.create_subscription(plan, request.user, return_url, cancel_url)
            
            # Get approval URL
            approval_url = None
            for link in subscription.links:
                if link.rel == "approve":
                    approval_url = link.href
                    break
            
            # Store pending subscription
            user_sub, created = UserSubscription.objects.get_or_create(user=request.user)
            user_sub.plan = plan.slug
            user_sub.paypal_subscription_id = subscription.id
            user_sub.status = 'active'  # Will be confirmed by webhook
            
            # Set end_date: extend from current end_date if active, otherwise 1 month from now
            from dateutil.relativedelta import relativedelta
            if user_sub.end_date and user_sub.end_date > timezone.now():
                # Extend from current end_date
                user_sub.end_date = user_sub.end_date + relativedelta(months=1)
            else:
                # New subscription or expired: set to 1 month from now
                user_sub.end_date = timezone.now() + relativedelta(months=1)
            
            user_sub.save()
            
            # Update user pro status immediately
            request.user.is_pro = (plan.slug == PlanType.PRO)
            request.user.save()

            
            return Response({
                'subscriptionId': subscription.id,
                'approvalUrl': approval_url
            }, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"PayPal checkout failed: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PayPalWebhookView(views.APIView):
    """Handle PayPal webhook events."""
    permission_classes = (permissions.AllowAny,)
    
    def post(self, request):
        event_type = request.data.get('event_type')
        resource = request.data.get('resource')
        
        logger.info(f"Received PayPal webhook event: {event_type}")
        
        if event_type == 'BILLING.SUBSCRIPTION.ACTIVATED':
            handle_paypal_subscription_activated(resource)
        elif event_type == 'BILLING.SUBSCRIPTION.CANCELLED':
            handle_paypal_subscription_cancelled(resource)
        
        return Response(status=status.HTTP_200_OK)

def handle_paypal_subscription_activated(resource):
    """Handle PayPal subscription activation."""
    try:
        subscription_id = resource['id']
        logger.info(f"Processing PayPal subscription activation: {subscription_id}")
        
        user_sub = UserSubscription.objects.get(paypal_subscription_id=subscription_id)
        user_sub.status = 'active'
        user_sub.start_date = timezone.now()
        
        # Set end_date: extend from current end_date if active, otherwise 1 month from now
        from dateutil.relativedelta import relativedelta
        if user_sub.end_date and user_sub.end_date > timezone.now():
            # Extend from current end_date (renewal)
            user_sub.end_date = user_sub.end_date + relativedelta(months=1)
        else:
            # New subscription or expired: set to 1 month from now
            user_sub.end_date = timezone.now() + relativedelta(months=1)
        
        user_sub.save()
        
        # Update user pro status
        user = user_sub.user
        user.is_pro = (user_sub.plan == PlanType.PRO)
        user.save()
        
        logger.info(f"PayPal subscription activated for user {user.email}")
    except UserSubscription.DoesNotExist:
        logger.warning(f"Subscription not found for PayPal ID: {subscription_id}")
    except Exception as e:
        logger.error(f"Error handling PayPal activation: {str(e)}")

def handle_paypal_subscription_cancelled(resource):
    """Handle PayPal subscription cancellation."""
    try:
        subscription_id = resource['id']
        user_sub = UserSubscription.objects.get(paypal_subscription_id=subscription_id)
        user_sub.status = 'canceled'
        user_sub.end_date = timezone.now()
        user_sub.save()
        
        user = user_sub.user
        user.is_pro = False
        user.save()
        
        logger.info(f"PayPal subscription canceled for user {user.email}")
    except UserSubscription.DoesNotExist:
        logger.warning(f"Subscription not found for PayPal ID: {subscription_id}")
    except Exception as e:
        logger.error(f"Error handling PayPal cancellation: {str(e)}")

# Cancel Subscription View
class CancelSubscriptionView(views.APIView):
    """Cancel user's active subscription."""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        try:
            subscription = UserSubscription.objects.get(user=request.user, status='active')
        except UserSubscription.DoesNotExist:
            return Response({'error': 'No active subscription found'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            # Cancel on payment provider
            if subscription.stripe_subscription_id:
                stripe_utils.cancel_subscription(subscription.stripe_subscription_id)
            elif subscription.paypal_subscription_id:
                paypal_utils.cancel_subscription(subscription.paypal_subscription_id)
            
            # Update local subscription
            subscription.status = 'canceled'
            subscription.end_date = timezone.now()
            subscription.save()
            
            # Update user pro status
            request.user.is_pro = False
            request.user.save()
            
            logger.info(f"Subscription canceled for user {request.user.email}")
            return Response({'message': 'Subscription canceled successfully'}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Subscription cancellation failed: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
