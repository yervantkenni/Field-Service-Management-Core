from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Customer, ServiceLocation, Job, Technician, JobSchedule


class TechnicianWorkflowTests(APITestCase):

    def setUp(self):
        self.customer = Customer.objects.create(
            name="Test Customer"
        )

        self.location = ServiceLocation.objects.create(
            customer=self.customer,
            address="123 Test Street"
        )

        self.job = Job.objects.create(
            customer=self.customer,
            service_location=self.location,
            job_type="Plumbing",
            description="Repair leaking water heater",
            status=Job.Status.SCHEDULED,
        )

        self.technician = Technician.objects.create(
            name="Alex Rivera",
            active=True,
        )

        start = timezone.now() + timedelta(days=1)

        JobSchedule.objects.create(
            job=self.job,
            technician=self.technician,
            start_at=start,
            end_at=start + timedelta(hours=2),
        )

        self.url = f"/jobs/{self.job.id}/"

    def test_technician_notes_can_be_saved(self):
        response = self.client.patch(
            self.url,
            {
                "technician_notes": (
                    "Inspected water heater and found leaking connection."
                )
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.job.refresh_from_db()

        self.assertIn(
            "leaking connection",
            self.job.technician_notes,
        )

    def test_technician_can_start_job(self):
        response = self.client.patch(
            self.url,
            {"status": "in_progress"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Job.Status.IN_PROGRESS)

    def test_technician_can_complete_job(self):
        self.job.status = Job.Status.IN_PROGRESS
        self.job.save()

        response = self.client.patch(
            self.url,
            {
                "status": "completed",
                "technician_notes": "Repaired leak and tested connection.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.job.refresh_from_db()

        self.assertEqual(self.job.status, Job.Status.COMPLETED)
        self.assertIn("Repaired leak", self.job.technician_notes)

    def test_invalid_job_status_is_rejected(self):
        response = self.client.patch(
            self.url,
            {"status": "unknown_status"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Job.Status.SCHEDULED)
