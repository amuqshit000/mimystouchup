from django.urls import path

from . import views

app_name = "beauty"

urlpatterns = [
    path("services/", views.service_list, name="service_list"),
    path("services/<slug:slug>/", views.service_detail, name="service_detail"),
    path("portfolio/", views.portfolio, name="portfolio"),
    path("availability/", views.availability_view, name="availability"),
    path("enquire/", views.enquiry, name="enquiry"),
]
