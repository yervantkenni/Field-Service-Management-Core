from rest_framework import serializers
from .models import Customer, ServiceLocation, Job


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

class JobSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(
        source="customer.name",
        read_only=True
    )

    service_address = serializers.CharField(
        source="service_location.address",
        read_only=True
    )

    class Meta:
        model = Job
        fields = [
            "id",
            "customer",
            "customer_name",
            "service_location",
            "service_address",
            "job_type",
            "description",
            "priority",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        customer = attrs.get(
            "customer",
            getattr(self.instance, "customer", None)
        )

        location = attrs.get(
            "service_location",
            getattr(self.instance, "service_location", None)
        )

        if customer and location:
            if location.customer_id != customer.id:
                raise serializers.ValidationError({
                    "service_location":
                    "This service location does not belong to the selected customer."
                })

        return attrs
