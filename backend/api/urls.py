from django.urls import path

from api import views

urlpatterns = [
    path("", views.root, name="root"),
    path("health", views.health, name="health"),

    # Customer Management
    path(
        "customers/",
        views.CustomerListCreateView.as_view(),
        name="customer-list",
    ),
    path(
        "customers/<int:pk>/",
        views.CustomerDetailView.as_view(),
        name="customer-detail",
    ),
    path(
        "customers/<int:customer_id>/locations/",
        views.ServiceLocationListCreateView.as_view(),
        name="customer-locations",
    ),
    path(
        "customers/<int:customer_id>/locations/<int:pk>/",
        views.ServiceLocationDetailView.as_view(),
        name="customer-location-detail",
    ),

    # Job Management
    path(
        "jobs/",
        views.JobListCreateView.as_view(),
        name="job-list",
    ),
    path(
        "jobs/<int:pk>/",
        views.JobDetailView.as_view(),
        name="job-detail",
    ),

    # Technician Management
    path(
        "technicians/",
        views.TechnicianListCreateView.as_view(),
        name="technician-list",
    ),
    path(
        "technicians/<int:pk>/",
        views.TechnicianDetailView.as_view(),
        name="technician-detail",
    ),
    
    # Scheduling and Dispatch
    path(
        "schedules/",
        views.JobScheduleListCreateView.as_view(),
        name="schedule-list",
    ),
    path(
        "schedules/<int:pk>/",
         views.JobScheduleDetailView.as_view(),
         name="schedule-detail",
    ),
    
    # Price List
    path(
        "price-list/",
        views.PriceListItemListCreateView.as_view(),
        name="price-list",
    ),
    path(
        "price-list/<int:pk>/",
        views.PriceListItemDetailView.as_view(),
        name="price-list-detail",
    ),
    
    # Invoices
    path(
        "invoices/",
        views.InvoiceListCreateView.as_view(),
        name="invoice-list",
    ),
    path(
        "invoices/<int:pk>/",
        views.InvoiceDetailView.as_view(),
        name="invoice-detail",
    ),
    
    # Invoice Line Items
    path(
        "invoices/<int:invoice_id>/items/",
        views.InvoiceLineItemListCreateView.as_view(),
        name="invoice-items",
    ),
    
    # Dashboard
    path(
        "dashboard/",
        views.dashboard,
        name="dashboard",
    ),
]