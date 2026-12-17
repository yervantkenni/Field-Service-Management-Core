from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import (
    Customer,
    ServiceLocation,
    Job,
    Technician,
    JobSchedule,
    Invoice,
    InvoiceLineItem,
)


@override_settings(BUSINESS_TIME_ZONE="America/Chicago")
class DashboardAPITests(APITestCase):

    def setUp(self):
        self.business_tz = ZoneInfo("America/Chicago")
        self.today = timezone.localdate(
            timezone.now(),
            self.business_tz,
        )

        self.customer = Customer.objects.create(
            name="Dashboard Test Customer"
        )

        self.location = ServiceLocation.objects.create(
            customer=self.customer,
            address="123 Test Street"
        )

        self.open_job = self.create_job(
            "Plumbing",
            Job.Status.NEW,
        )

        self.completed_job = self.create_job(
            "HVAC",
            Job.Status.COMPLETED,
        )

        self.technician = Technician.objects.create(
            name="Alex Rivera",
        )

        start = datetime.combine(
            self.today,
            time(10, 0),
            tzinfo=self.business_tz,
        )

        JobSchedule.objects.create(
            job=self.open_job,
            technician=self.technician,
            start_at=start,
            end_at=start + timedelta(hours=2),
        )

        monday = self.today - timedelta(
            days=self.today.weekday()
        )

        self.payment_date = datetime.combine(
            monday,
            time(12, 0),
            tzinfo=self.business_tz,
        )

        self.invoice = Invoice.objects.create(
            job=self.completed_job,
            status=Invoice.Status.PAID,
            paid_at=self.payment_date,
            tax_rate=Decimal("0.0000"),
        )

        InvoiceLineItem.objects.create(
            invoice=self.invoice,
            description="Inspection",
            quantity=Decimal("1.00"),
            unit_price=Decimal("85.00"),
        )

    def create_job(self, job_type, status):
        return Job.objects.create(
            customer=self.customer,
            service_location=self.location,
            job_type=job_type,
            description="Test service",
            status=status,
        )

    def test_dashboard_counts_jobs_correctly(self):
        response = self.client.get("/dashboard/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["jobs_today"], 1)
        self.assertEqual(response.data["open_jobs"], 1)
        self.assertEqual(response.data["completed_jobs"], 1)

    def test_dashboard_calculates_weekly_revenue(self):
        response = self.client.get("/dashboard/")

        self.assertEqual(
            response.data["weekly_revenue"],
            "85.00",
        )

    def test_unpaid_invoice_excluded_from_revenue(self):
        another_job = self.create_job(
            "Electrical",
            Job.Status.COMPLETED,
        )

        unpaid = Invoice.objects.create(
            job=another_job,
            status=Invoice.Status.UNPAID,
        )

        InvoiceLineItem.objects.create(
            invoice=unpaid,
            description="Electrical Repair",
            quantity=Decimal("1.00"),
            unit_price=Decimal("200.00"),
        )

        response = self.client.get("/dashboard/")

        self.assertEqual(
            response.data["weekly_revenue"],
            "85.00",
        )

    def test_previous_week_payment_excluded(self):
        self.invoice.paid_at = (
            self.payment_date - timedelta(days=7)
        )
        self.invoice.save(update_fields=["paid_at"])

        response = self.client.get("/dashboard/")

        self.assertEqual(
            response.data["weekly_revenue"],
            "0.00",
        )

    def test_tomorrow_appointment_not_counted(self):
        tomorrow_job = self.create_job(
            "Roofing",
            Job.Status.SCHEDULED,
        )

        tomorrow = datetime.combine(
            self.today + timedelta(days=1),
            time(10, 0),
            tzinfo=self.business_tz,
        )

        JobSchedule.objects.create(
            job=tomorrow_job,
            technician=self.technician,
            start_at=tomorrow,
            end_at=tomorrow + timedelta(hours=1),
        )

        response = self.client.get("/dashboard/")

        self.assertEqual(response.data["jobs_today"], 1)
