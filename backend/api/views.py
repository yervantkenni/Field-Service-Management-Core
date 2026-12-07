from django.db import DatabaseError, connection
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import generics, filters
from .models import Customer, ServiceLocation, Job
from .serializers import CustomerSerializer, ServiceLocationSerializer, JobSerializer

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
