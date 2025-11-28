from django.db import models
from django.conf import settings

from dataclasses import dataclass
from django.utils.translation import gettext_lazy as _

class PlanType(models.TextChoices):
    FREE = 'free', _('Free')
    PRO = 'pro', _('Pro')

@dataclass
class Plan:
    name: str
    slug: str
    price: float
    stripe_price_id: str = None
    paypal_plan_id: str = None

def get_plans():
    """Get the plans dictionary. Lazy-loaded to avoid settings access at module import time."""
    return {
        PlanType.FREE: Plan(
            name='Free',
            slug=PlanType.FREE,
            price=0.00,
            stripe_price_id=None,
            paypal_plan_id=None
        ),
        PlanType.PRO: Plan(
            name='Pro',
            slug=PlanType.PRO,
            price=10.00,
            stripe_price_id=getattr(settings, 'STRIPE_PRICE_ID_PRO', 'price_dummy_pro'),
            paypal_plan_id=getattr(settings, 'PAYPAL_PLAN_ID_PRO', 'P-dummy_pro')
        ),
    }

class UserSubscription(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('canceled', 'Canceled'),
        ('expired', 'Expired'),
    )
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscription')
    plan = models.CharField(max_length=20, choices=PlanType.choices, default=PlanType.FREE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField(null=True, blank=True)
    stripe_subscription_id = models.CharField(max_length=100, blank=True, null=True)
    paypal_subscription_id = models.CharField(max_length=100, blank=True, null=True)

    @property
    def plan_details(self):
        return get_plans().get(self.plan)
    
    @property
    def is_active(self):
        """Check if subscription is truly active (considering end_date)."""
        from django.utils import timezone
        
        if self.status != 'active':
            return False
        
        # If end_date is set and in the past, subscription is expired
        if self.end_date and self.end_date < timezone.now():
            return False
        
        return True

    def __str__(self):
        return f"{self.user.email} - {self.plan_details.name if self.plan_details else self.plan}"
