from django.db import DatabaseError, connection, transaction
from django.db.models.deletion import ProtectedError

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import generics, filters
from rest_framework.exceptions import ValidationError

from .models import Customer, ServiceLocation, Job, Technician, JobSchedule

from .serializers import (
    CustomerSerializer,
    ServiceLocationSerializer,
    JobSerializer,
    TechnicianSerializer,
    JobScheduleSerializer,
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
