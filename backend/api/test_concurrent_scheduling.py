from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import close_old_connections, connections
from django.test import TransactionTestCase
from rest_framework.test import APIClient

from .models import (
    Customer,
    ServiceLocation,
    Job,
    Technician,
    JobSchedule,
)


class ConcurrentSchedulingTests(TransactionTestCase):

    def setUp(self):
        self.customer = Customer.objects.create(
            name="Concurrent Test Customer"
        )

        self.location = ServiceLocation.objects.create(
            customer=self.customer,
            address="123 Test Street"
        )

        self.job1 = Job.objects.create(
            customer=self.customer,
            service_location=self.location,
            job_type="Plumbing",
            description="Repair sink"
        )

        self.job2 = Job.objects.create(
            customer=self.customer,
            service_location=self.location,
            job_type="HVAC",
            description="Repair AC"
        )

        self.technician = Technician.objects.create(
            name="Alex Rivera",
            active=True
        )

    def test_simultaneous_overlapping_requests(self):
        # Both jobs request the same technician and time slot.
        appointment = {
            "technician": self.technician.id,
            "start_at": "2027-01-15T15:00:00Z",
            "end_at": "2027-01-15T17:00:00Z",
        }

        # Coordinate the start of both requests.
        barrier = Barrier(2)

        def create_schedule(job_id):
            close_old_connections()

            try:
                client = APIClient()
                barrier.wait(timeout=10)

                response = client.post(
                    "/schedules/",
                    {
                        **appointment,
                        "job": job_id,
                    },
                    format="json",
                )

                return response.status_code
            finally:
                connections.close_all()

        # Send the requests from separate threads.
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(
                create_schedule,
                self.job1.id,
            )

            second = executor.submit(
                create_schedule,
                self.job2.id,
            )

            results = [
                first.result(),
                second.result(),
            ]

        # One request succeeds; the other is rejected.
        self.assertCountEqual(results, [201, 400])

        # Only one appointment should exist.
        self.assertEqual(
            JobSchedule.objects.filter(
                technician=self.technician
            ).count(),
            1,
        )

        # The accepted job is scheduled.
        self.assertEqual(
            Job.objects.filter(
                status=Job.Status.SCHEDULED
            ).count(),
            1,
        )

        # The rejected job remains new.
        self.assertEqual(
            Job.objects.filter(
                status=Job.Status.NEW
            ).count(),
            1,
        )
