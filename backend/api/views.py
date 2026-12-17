from django.db import DatabaseError, connection, transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.conf import settings
from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import generics, filters
from rest_framework.exceptions import ValidationError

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

from .serializers import (
    CustomerSerializer,
    ServiceLocationSerializer,
    JobSerializer,
    TechnicianSerializer,
    JobScheduleSerializer,
    PriceListItemSerializer,
    InvoiceSerializer,
    InvoiceLineItemSerializer,
)



@api_view(["GET"])
def root(request):
    return Response({"message": "Field Service Management API is running"})


@api_view(["GET"])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return Response(
            {"detail": "Database connection unavailable"},
            status=503,
        )

    return Response({"status": "ok", "database": "connected"})


class CustomerListCreateView(generics.ListCreateAPIView):
    queryset = Customer.objects.all().order_by("id")
    serializer_class = CustomerSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "email", "phone"]


class CustomerDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer


class ServiceLocationListCreateView(generics.ListCreateAPIView):
    serializer_class = ServiceLocationSerializer

    def get_queryset(self):
        return ServiceLocation.objects.filter(
            customer_id=self.kwargs["customer_id"]
        )

    def perform_create(self, serializer):
        from django.shortcuts import get_object_or_404

        customer = get_object_or_404(
            Customer,
            pk=self.kwargs["customer_id"],
        )
        serializer.save(customer=customer)


class ServiceLocationDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ServiceLocationSerializer

    def get_queryset(self):
        return ServiceLocation.objects.filter(
            customer_id=self.kwargs["customer_id"]
        )

# List existing jobs and create new work orders
class JobListCreateView(generics.ListCreateAPIView):
    queryset = Job.objects.select_related(
        "customer",
        "service_location"
    ).order_by("-created_at")

    serializer_class = JobSerializer

    filter_backends = [filters.SearchFilter]

    search_fields = [
        "job_type",
        "description",
        "customer__name",
    ]


# Retrieve, update, or delete a specific job
class JobDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Job.objects.select_related(
        "customer",
        "service_location"
    )

    serializer_class = JobSerializer


# List all technicians or create a new technician
class TechnicianListCreateView(generics.ListCreateAPIView):
    queryset = Technician.objects.order_by("name", "id")
    serializer_class = TechnicianSerializer


# View, update, or delete an individual technician
class TechnicianDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Technician.objects.all()
    serializer_class = TechnicianSerializer

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({
                "detail": (
                    "This technician has scheduled jobs. "
                    "Reassign or remove those schedules before deleting."
                )
            })

# Scheduling and Dispatch

def check_schedule_conflicts(technician, start_at, end_at, exclude_id=None):
    # A technician cannot have overlapping appointments
    conflicts = JobSchedule.objects.filter(
        technician=technician,
        start_at__lt=end_at,
        end_at__gt=start_at,
    )

    if exclude_id is not None:
        conflicts = conflicts.exclude(pk=exclude_id)

    if conflicts.exists():
        raise ValidationError({
            "detail": "This technician already has an appointment during that time."
        })


class JobScheduleListCreateView(generics.ListCreateAPIView):
    # View all appointments or create a new one
    queryset = JobSchedule.objects.select_related(
        "job", "technician"
    ).order_by("start_at")
    serializer_class = JobScheduleSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        data = serializer.validated_data

        # Lock the job and technician while scheduling
        job = Job.objects.select_for_update().get(pk=data["job"].pk)
        technician = Technician.objects.select_for_update().get(
            pk=data["technician"].pk
        )

        if not technician.active:
            raise ValidationError("Cannot assign an inactive technician.")

        if job.status == Job.Status.COMPLETED:
            raise ValidationError("Cannot schedule a completed job.")

        if JobSchedule.objects.filter(job=job).exists():
            raise ValidationError("This job already has an appointment.")

        check_schedule_conflicts(
            technician,
            data["start_at"],
            data["end_at"],
        )

        serializer.save()

        # Automatically update the work order status
        job.status = Job.Status.SCHEDULED
        job.save(update_fields=["status", "updated_at"])


class JobScheduleDetailView(generics.RetrieveUpdateDestroyAPIView):
    # View, update, or cancel an appointment
    queryset = JobSchedule.objects.select_related(
        "job", "technician"
    )
    serializer_class = JobScheduleSerializer

    @transaction.atomic
    def perform_update(self, serializer):
        instance = serializer.instance
        data = serializer.validated_data

        # Keep the appointment attached to its original job
        new_job = data.get("job", instance.job)
        if new_job.pk != instance.job_id:
            raise ValidationError(
                "Cannot change the job of an existing appointment."
            )

        Job.objects.select_for_update().get(pk=instance.job_id)

        # Lock both technicians if reassignment is happening
        technician = data.get("technician", instance.technician)
        technician_ids = sorted({
            instance.technician_id,
            technician.pk,
        })

        list(
            Technician.objects.select_for_update()
            .filter(pk__in=technician_ids)
            .order_by("pk")
        )

        instance.refresh_from_db()

        technician = data.get("technician", instance.technician)
        start_at = data.get("start_at", instance.start_at)
        end_at = data.get("end_at", instance.end_at)

        if end_at <= start_at:
            raise ValidationError("End time must be after start time.")

        if not technician.active:
            raise ValidationError("Cannot assign an inactive technician.")

        check_schedule_conflicts(
            technician,
            start_at,
            end_at,
            exclude_id=instance.pk,
        )

        serializer.save()

    @transaction.atomic
    def perform_destroy(self, instance):
        job = Job.objects.select_for_update().get(pk=instance.job_id)

        instance.delete()

        # Return the job to New when its appointment is canceled
        if job.status == Job.Status.SCHEDULED:
            job.status = Job.Status.NEW
            job.save(update_fields=["status", "updated_at"])


# Milestone 5 - Invoicing


class PriceListItemListCreateView(generics.ListCreateAPIView):
    queryset = PriceListItem.objects.order_by("name", "id")
    serializer_class = PriceListItemSerializer


class PriceListItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = PriceListItem.objects.all()
    serializer_class = PriceListItemSerializer


class InvoiceListCreateView(generics.ListCreateAPIView):
    queryset = Invoice.objects.select_related(
        "job"
    ).prefetch_related("items").order_by("-created_at")

    serializer_class = InvoiceSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        job_id = serializer.validated_data["job"].pk

        job = get_object_or_404(
            Job.objects.select_for_update(),
            pk=job_id,
        )

        if job.status != Job.Status.COMPLETED:
            raise ValidationError({
                "job": "Only completed jobs can be invoiced."
            })

        if Invoice.objects.filter(job=job).exists():
            raise ValidationError({
                "job": "This job already has an invoice."
            })

        serializer.save(
            job=job,
            status=Invoice.Status.UNPAID,
        )


class InvoiceDetailView(generics.RetrieveUpdateAPIView):
    queryset = Invoice.objects.select_related(
        "job"
    ).prefetch_related("items")

    serializer_class = InvoiceSerializer

    @transaction.atomic
    def perform_update(self, serializer):
        invoice = get_object_or_404(
            Invoice.objects.select_for_update(),
            pk=serializer.instance.pk,
        )

        if invoice.status == Invoice.Status.PAID:
            raise ValidationError({
                "status": "Paid invoices cannot be modified."
            })

        new_job = serializer.validated_data.get("job")

        if new_job and new_job.pk != invoice.job_id:
            raise ValidationError({
                "job": "Cannot change the invoice's job."
            })

        new_status = serializer.validated_data.get(
            "status",
            invoice.status,
        )

        if (
            new_status == Invoice.Status.PAID
            and not invoice.items.exists()
        ):
            raise ValidationError({
                "status": "Add at least one item before marking an invoice paid."
            })

        serializer.instance = invoice
        
        if new_status == Invoice.Status.PAID:
            serializer.save(paid_at=timezone.now())
        else:
            serializer.save()
            

class InvoiceLineItemListCreateView(generics.ListCreateAPIView):
    serializer_class = InvoiceLineItemSerializer

    def get_queryset(self):
        invoice = get_object_or_404(
            Invoice,
            pk=self.kwargs["invoice_id"],
        )

        return InvoiceLineItem.objects.filter(
            invoice=invoice
        ).order_by("id")

    @transaction.atomic
    def perform_create(self, serializer):
        invoice = get_object_or_404(
            Invoice.objects.select_for_update(),
            pk=self.kwargs["invoice_id"],
        )

        if invoice.status == Invoice.Status.PAID:
            raise ValidationError({
                "invoice": "Cannot add items to a paid invoice."
            })

        price_item = get_object_or_404(
            PriceListItem,
            pk=serializer.validated_data["price_list_item"].pk,
        )

        if not price_item.active:
            raise ValidationError({
                "price_list_item": "This price-list item is inactive."
            })

        # Copy the current price into the invoice line.
        serializer.save(
            invoice=invoice,
            description=price_item.name,
            unit_price=price_item.unit_price,
        )
        

# Milestone 6 - Dashboard & Reporting

@api_view(["GET"])
def dashboard(request):
    # Use the business's configured time zone
    business_tz = ZoneInfo(
        getattr(settings, "BUSINESS_TIME_ZONE", settings.TIME_ZONE)
    )

    today = timezone.localdate(timezone.now(), business_tz)

    # Today's appointment boundaries
    today_start = datetime.combine(
        today, time.min, tzinfo=business_tz
    )
    tomorrow_start = datetime.combine(
        today + timedelta(days=1),
        time.min,
        tzinfo=business_tz
    )

    # Current week: Monday through Sunday
    monday = today - timedelta(days=today.weekday())

    week_start = datetime.combine(
        monday, time.min, tzinfo=business_tz
    )
    next_week_start = datetime.combine(
        monday + timedelta(days=7),
        time.min,
        tzinfo=business_tz
    )

    jobs_today = JobSchedule.objects.filter(
        start_at__gte=today_start,
        start_at__lt=tomorrow_start,
    ).count()

    open_jobs = Job.objects.exclude(
        status=Job.Status.COMPLETED
    ).count()

    completed_jobs = Job.objects.filter(
        status=Job.Status.COMPLETED
    ).count()

    # Only count payments recorded during this week
    paid_invoices = Invoice.objects.filter(
        status=Invoice.Status.PAID,
        paid_at__gte=week_start,
        paid_at__lt=next_week_start,
    ).prefetch_related("items")

    weekly_revenue = sum(
        (invoice.total_amount for invoice in paid_invoices),
        Decimal("0.00"),
    )

    return Response({
        "date": today.isoformat(),
        "jobs_today": jobs_today,
        "open_jobs": open_jobs,
        "completed_jobs": completed_jobs,
        "weekly_revenue": f"{weekly_revenue:.2f}",
    })
