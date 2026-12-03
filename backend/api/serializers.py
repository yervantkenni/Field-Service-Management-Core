
from rest_framework import serializers
from .models import Customer, ServiceLocation


class ServiceLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceLocation
        fields = ["id", "customer", "address", "created_at"]
        read_only_fields = ["id", "customer", "created_at"]


class CustomerSerializer(serializers.ModelSerializer):
    service_locations = ServiceLocationSerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = Customer
        fields = [
            "id",
            "name",
            "email",
            "phone",
            "created_at",
            "service_locations",
        ]
        read_only_fields = ["id", "created_at"]
