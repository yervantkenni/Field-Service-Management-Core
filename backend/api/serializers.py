from rest_framework import serializers
from .models import Customer, ServiceLocation, Job, Technician, JobSchedule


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
            "technician_notes",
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

class TechnicianSerializer(serializers.ModelSerializer):
    class Meta:
        model = Technician
        fields = [
            "id",
            "name",
            "phone",
            "active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

class JobScheduleSerializer(serializers.ModelSerializer):
    technician_name = serializers.CharField(
        source="technician.name",
        read_only=True
    )

    class Meta:
        model = JobSchedule
        fields = [
            "id",
            "job",
            "technician",
            "technician_name",
            "start_at",
            "end_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
        ]

    def validate(self, attrs):
        job = attrs.get("job", getattr(self.instance, "job", None))
        technician = attrs.get(
            "technician",
            getattr(self.instance, "technician", None)
        )
        start = attrs.get(
            "start_at",
            getattr(self.instance, "start_at", None)
        )
        end = attrs.get(
            "end_at",
            getattr(self.instance, "end_at", None)
        )

        # Appointment must end after it begins
        if start and end and end <= start:
            raise serializers.ValidationError(
                "End time must be after start time."
            )

        # Only active technicians can be assigned
        if technician and not technician.active:
            raise serializers.ValidationError(
                "Cannot schedule an inactive technician."
            )

        # Each job can have only one current appointment
        if job:
            existing = JobSchedule.objects.filter(job=job)

            if self.instance:
                existing = existing.exclude(pk=self.instance.pk)

            if existing.exists():
                raise serializers.ValidationError(
                    "This job already has an appointment."
                )

        # Check for overlapping appointments
        if technician and start and end:
            conflicts = JobSchedule.objects.filter(
                technician=technician,
                start_at__lt=end,
                end_at__gt=start
            )

            if self.instance:
                conflicts = conflicts.exclude(pk=self.instance.pk)

            if conflicts.exists():
                raise serializers.ValidationError(
                    "This technician is already scheduled "
                    "during that time."
                )

        return attrs
