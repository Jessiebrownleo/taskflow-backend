from rest_framework import serializers
from .models import UserSubscription

class PlanSerializer(serializers.Serializer):
    name = serializers.CharField()
    slug = serializers.CharField()
    price = serializers.DecimalField(max_digits=6, decimal_places=2)
    stripe_price_id = serializers.CharField(required=False, allow_null=True)
    paypal_plan_id = serializers.CharField(required=False, allow_null=True)

class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(source='plan_details', read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = UserSubscription
        fields = '__all__'

class SubscribeSerializer(serializers.Serializer):
    plan_slug = serializers.CharField(required=True)
    payment_method = serializers.ChoiceField(choices=['stripe', 'paypal'])
    payment_id = serializers.CharField(required=True) # Mock ID or Real ID to verify
