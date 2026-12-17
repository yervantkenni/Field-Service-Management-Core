from django.db import models
from decimal import Decimal, ROUND_HALF_UP
from django.core.validators import MinValueValidator, MaxValueValidator


class Customer(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(
        max_length=255,
        unique=True,
        null=True,
        blank=True,
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ServiceLocation(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="service_locations",
    )
    address = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.customer.name} - {self.address}"

class Job(models.Model):

    # Available job statuses
    class Status(models.TextChoices):
        NEW = "new", "New"
        SCHEDULED = "scheduled", "Scheduled"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"

    # Available job priorities
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    # Customer requesting the service
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="jobs"
    )

    # Address where the job takes place
    service_location = models.ForeignKey(
        ServiceLocation,
        on_delete=models.PROTECT,
        related_name="jobs"
    )

    # Job information
    job_type = models.CharField(max_length=100)

    description = models.TextField()
    
    # Notes entered by the assigned technician
    technician_notes = models.TextField(
        blank=True,
        default=""
    )

    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.NORMAL
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Job #{self.id} - {self.job_type}"
    

class Technician(models.Model):
    name = models.CharField(max_length=100)

    phone = models.CharField(
        max_length=20,
        blank=True
    )

    active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class JobSchedule(models.Model):
    # Each job has one current appointment
    job = models.OneToOneField(
        Job,
        on_delete=models.CASCADE,
        related_name="schedule"
    )

    # Technician assigned to the job
    technician = models.ForeignKey(
        Technician,
        on_delete=models.PROTECT,
        related_name="schedules"
    )

    # Appointment start and end times
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    end_at__gt=models.F("start_at")
                ),
                name="schedule_end_after_start"
            )
        ]

    def __str__(self):
        return (
            f"Job #{self.job_id} - "
            f"{self.technician.name}"
        )


# Milestone 5 - Invoicing

class PriceListItem(models.Model):
    # Standard services that can be added to invoices
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Invoice(models.Model):
    class Status(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        PAID = "paid", "Paid"

    # Each work order can have one invoice
    job = models.OneToOneField(
        Job,
        on_delete=models.PROTECT,
        related_name="invoice",
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.UNPAID,
    )
    
    # Date and time when payment was recorded
    paid_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    # Configurable tax rate, e.g. 0.0925 = 9.25%
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[
            MinValueValidator(Decimal("0")),
            MaxValueValidator(Decimal("1")),
        ],
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def subtotal(self):
        return sum(
            (item.line_total for item in self.items.all()),
            Decimal("0.00"),
        )

    @property
    def tax_amount(self):
        return (self.subtotal * self.tax_rate).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    @property
    def total_amount(self):
        return self.subtotal + self.tax_amount

    def __str__(self):
        return f"Invoice #{self.id} - Job #{self.job_id}"


class InvoiceLineItem(models.Model):
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="items",
    )

    price_list_item = models.ForeignKey(
        PriceListItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    description = models.CharField(max_length=255)

    quantity = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal("1.00"),
        validators=[MinValueValidator(Decimal("0.01"))],
    )

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    @property
    def line_total(self):
        return (self.quantity * self.unit_price).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    def __str__(self):
        return self.description
