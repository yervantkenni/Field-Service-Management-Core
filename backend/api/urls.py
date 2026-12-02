from django.urls import path

from api import views

urlpatterns = [
    path("", views.root, name="root"),
    path("health", views.health, name="health"),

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
]
