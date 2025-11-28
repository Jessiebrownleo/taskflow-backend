from django.contrib import admin
from .models import UserSubscription

@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan', 'status', 'start_date', 'end_date')
    list_filter = ('plan', 'status')
    search_fields = ('user__email', 'stripe_subscription_id', 'paypal_subscription_id')

