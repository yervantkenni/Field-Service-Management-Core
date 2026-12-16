from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    Customer,
    ServiceLocation,
    Job,
    PriceListItem,
)


class InvoicingAPITests(APITestCase):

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
            description="Repair water heater",
            status=Job.Status.COMPLETED,
        )

        self.price_item = PriceListItem.objects.create(
            name="Water Heater Inspection",
            description="Diagnostic inspection",
            unit_price=Decimal("85.00"),
            active=True,
        )

    def create_invoice(self, tax_rate="0.0000"):
        response = self.client.post(
            "/invoices/",
            {
                "job": self.job.id,
                "tax_rate": tax_rate,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        return response.data["id"]

    def add_item(self, invoice_id, quantity="1.00"):
        return self.client.post(
            f"/invoices/{invoice_id}/items/",
            {
                "price_list_item": self.price_item.id,
                "quantity": quantity,
            },
            format="json",
        )

    def test_completed_job_can_be_invoiced(self):
        invoice_id = self.create_invoice()

        response = self.client.get(
            f"/invoices/{invoice_id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "unpaid")
        self.assertEqual(response.data["total_amount"], "0.00")

    def test_unfinished_job_cannot_be_invoiced(self):
        self.job.status = Job.Status.NEW
        self.job.save()

        response = self.client.post(
            "/invoices/",
            {"job": self.job.id},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_invoice_is_rejected(self):
        self.create_invoice()

        response = self.client.post(
            "/invoices/",
            {"job": self.job.id},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_invoice_calculates_totals(self):
        invoice_id = self.create_invoice(
            tax_rate="0.0500"
        )

        response = self.add_item(
            invoice_id,
            quantity="2.00",
        )

        self.assertEqual(response.status_code, 201)

        response = self.client.get(
            f"/invoices/{invoice_id}/"
        )

        self.assertEqual(response.data["subtotal"], "170.00")
        self.assertEqual(response.data["tax_amount"], "8.50")
        self.assertEqual(response.data["total_amount"], "178.50")

    def test_invalid_quantity_is_rejected(self):
        invoice_id = self.create_invoice()

        response = self.add_item(
            invoice_id,
            quantity="0.00",
        )

        self.assertEqual(response.status_code, 400)

    def test_empty_invoice_cannot_be_paid(self):
        invoice_id = self.create_invoice()

        response = self.client.patch(
            f"/invoices/{invoice_id}/",
            {"status": "paid"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_paid_invoice_cannot_be_modified(self):
        invoice_id = self.create_invoice()

        self.assertEqual(
            self.add_item(invoice_id).status_code,
            201,
        )

        paid_response = self.client.patch(
            f"/invoices/{invoice_id}/",
            {"status": "paid"},
            format="json",
        )

        self.assertEqual(paid_response.status_code, 200)

        edit_response = self.client.patch(
            f"/invoices/{invoice_id}/",
            {"tax_rate": "0.0500"},
            format="json",
        )

        self.assertEqual(edit_response.status_code, 400)

        add_response = self.add_item(invoice_id)

        self.assertEqual(add_response.status_code, 400)

    def test_invoice_keeps_original_price(self):
        invoice_id = self.create_invoice()

        response = self.add_item(invoice_id)
        self.assertEqual(response.status_code, 201)

        # Change the price list after invoicing
        self.price_item.unit_price = Decimal("125.00")
        self.price_item.save()

        response = self.client.get(
            f"/invoices/{invoice_id}/"
        )

        self.assertEqual(
            response.data["items"][0]["unit_price"],
            "85.00",
        )

        self.assertEqual(
            response.data["total_amount"],
            "85.00",
        )
