from rest_framework import serializers
from .models import (
    Customer, 
    ServiceLocation, 
    Job, 
    Technician, 
    JobSchedule, 
    PriceListItem, 
    Invoice, 
    InvoiceLineItem, 
    )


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


# Milestone 5 - Invoicing


class PriceListItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceListItem
        fields = [
            "id",
            "name",
            "description",
            "unit_price",
            "active",
        ]
        read_only_fields = ["id"]


class InvoiceLineItemSerializer(serializers.ModelSerializer):
    price_list_item = serializers.PrimaryKeyRelatedField(
        queryset=PriceListItem.objects.filter(active=True)
    )

    line_total = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = InvoiceLineItem
        fields = [
            "id",
            "invoice",
            "price_list_item",
            "description",
            "quantity",
            "unit_price",
            "line_total",
        ]
        read_only_fields = [
            "id",
            "invoice",
            "description",
            "unit_price",
            "line_total",
        ]


class InvoiceSerializer(serializers.ModelSerializer):
    items = InvoiceLineItemSerializer(
        many=True,
        read_only=True,
    )

    subtotal = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True,
    )

    tax_amount = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True,
    )

    total_amount = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = Invoice
        fields = [
            "id",
            "job",
            "status",
            "tax_rate",
            "items",
            "subtotal",
            "tax_amount",
            "total_amount",
            "paid_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "paid_at",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        if self.instance is None:
            job = attrs.get("job")

            # Only completed jobs can be invoiced.
            if job and job.status != Job.Status.COMPLETED:
                raise serializers.ValidationError({
                    "job": "Only completed jobs can be invoiced."
                })

            # New invoices must start unpaid.
            if attrs.get("status", Invoice.Status.UNPAID) != Invoice.Status.UNPAID:
                raise serializers.ValidationError({
                    "status": "New invoices must start unpaid."
                })

        else:
            # An invoice cannot be moved to a different job.
            new_job = attrs.get("job")

            if new_job and new_job.pk != self.instance.job_id:
                raise serializers.ValidationError({
                    "job": "Cannot change the invoice's job."
                })

            if self.instance.status == Invoice.Status.PAID:
                raise serializers.ValidationError({
                    "status": "Paid invoices cannot be modified."
                })

        return attrs
