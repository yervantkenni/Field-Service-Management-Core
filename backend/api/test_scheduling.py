from datetime import datetime, timedelta, timezone

from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    Customer,
    ServiceLocation,
    Job,
    Technician,
    JobSchedule,
)


class SchedulingAPITests(APITestCase):

    def setUp(self):
        # Create a customer and service location
        self.customer = Customer.objects.create(
            name="Test Customer"
        )

        self.location = ServiceLocation.objects.create(
            customer=self.customer,
            address="123 Test Street"
        )

        # Create two work orders
        self.job1 = Job.objects.create(
            customer=self.customer,
            service_location=self.location,
            job_type="Plumbing",
            description="Repair leaking pipe"
        )

        self.job2 = Job.objects.create(
            customer=self.customer,
            service_location=self.location,
            job_type="HVAC",
            description="Repair air conditioner"
        )

        # Create a technician
        self.technician = Technician.objects.create(
            name="Alex Rivera",
            active=True
        )

        # First appointment: 9 AM to 11 AM Central
        self.start = datetime(
            2026, 12, 10, 15, 0,
            tzinfo=timezone.utc
        )
        self.end = self.start + timedelta(hours=2)

        # Schedule the first job
        response = self.client.post(
            "/schedules/",
            {
                "job": self.job1.id,
                "technician": self.technician.id,
                "start_at": self.start.isoformat(),
                "end_at": self.end.isoformat()
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

    def test_appointment_created(self):
        self.assertEqual(JobSchedule.objects.count(), 1)

    def test_job_status_updates_to_scheduled(self):
        self.job1.refresh_from_db()
        self.assertEqual(self.job1.status, "scheduled")

    def test_overlapping_appointment_rejected(self):
        response = self.client.post(
            "/schedules/",
            {
                "job": self.job2.id,
                "technician": self.technician.id,
                "start_at": (
                    self.start + timedelta(hours=1)
                ).isoformat(),
                "end_at": (
                    self.end + timedelta(hours=1)
                ).isoformat()
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(JobSchedule.objects.count(), 1)

    def test_non_overlapping_appointment_allowed(self):
        response = self.client.post(
            "/schedules/",
            {
                "job": self.job2.id,
                "technician": self.technician.id,
                "start_at": self.end.isoformat(),
                "end_at": (
                    self.end + timedelta(hours=1)
                ).isoformat()
            },
            format="json"
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(JobSchedule.objects.count(), 2)

    def test_invalid_appointment_times_rejected(self):
        response = self.client.post(
            "/schedules/",
            {
                "job": self.job2.id,
                "technician": self.technician.id,
                "start_at": self.end.isoformat(),
                "end_at": self.start.isoformat()
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_inactive_technician_rejected(self):
        self.technician.active = False
        self.technician.save()

        response = self.client.post(
            "/schedules/",
            {
                "job": self.job2.id,
                "technician": self.technician.id,
                "start_at": self.end.isoformat(),
                "end_at": (
                    self.end + timedelta(hours=1)
                ).isoformat()
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_cancel_appointment_resets_job_status(self):
        schedule = JobSchedule.objects.get(job=self.job1)

        response = self.client.delete(
            f"/schedules/{schedule.id}/"
        )

        self.assertEqual(response.status_code, 204)

        self.job1.refresh_from_db()
        self.assertEqual(self.job1.status, "new")
        self.assertEqual(JobSchedule.objects.count(), 0)
