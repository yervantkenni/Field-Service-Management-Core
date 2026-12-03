from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Customer, ServiceLocation


class CustomerAPITests(APITestCase):

    def setUp(self):
        # Create a test customer
        self.customer = Customer.objects.create(
            name="John Smith",
            email="john@example.com",
            phone="615-555-0101"
        )

        # Create a test service location
        self.location = ServiceLocation.objects.create(
            customer=self.customer,
            address="123 Main St, Nashville, TN"
        )

    # Test retrieving customers
    def test_get_customers(self):
        response = self.client.get("/customers/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )
        self.assertEqual(len(response.data), 1)

    # Test creating a customer
    def test_create_customer(self):
        data = {
            "name": "Sarah Johnson",
            "email": "sarah@example.com",
            "phone": "615-555-0102"
        }

        response = self.client.post(
            "/customers/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )
        self.assertEqual(Customer.objects.count(), 2)

    # Test searching for a customer
    def test_search_customer(self):
        response = self.client.get(
            "/customers/?search=John"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )
        self.assertEqual(len(response.data), 1)

    # Test updating a customer
    def test_update_customer(self):
        response = self.client.patch(
            f"/customers/{self.customer.id}/",
            {"phone": "615-555-0199"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.customer.refresh_from_db()

        self.assertEqual(
            self.customer.phone,
            "615-555-0199"
        )

    # Test deleting a customer
    def test_delete_customer(self):
        response = self.client.delete(
            f"/customers/{self.customer.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )
        self.assertEqual(Customer.objects.count(), 0)

        # Customer locations should also be deleted
        self.assertEqual(ServiceLocation.objects.count(), 0)

    # Test rejecting an empty customer name
    def test_customer_validation(self):
        response = self.client.post(
            "/customers/",
            {"name": ""},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    # Test adding a service location
    def test_add_service_location(self):
        response = self.client.post(
            f"/customers/{self.customer.id}/locations/",
            {"address": "456 Oak Ave, Nashville, TN"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )
        self.assertEqual(ServiceLocation.objects.count(), 2)

    # Test updating a service location
    def test_update_service_location(self):
        response = self.client.patch(
            f"/customers/{self.customer.id}/locations/{self.location.id}/",
            {"address": "500 Main St, Nashville, TN"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.location.refresh_from_db()
        self.assertEqual(
            self.location.address,
            "500 Main St, Nashville, TN"
        )

    # Test deleting a service location
    def test_delete_service_location(self):
        response = self.client.delete(
            f"/customers/{self.customer.id}/locations/{self.location.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )
        self.assertEqual(ServiceLocation.objects.count(), 0)

        # Deleting an address should not delete the customer
        self.assertEqual(Customer.objects.count(), 1)
