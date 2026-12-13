from django.urls import path

from . import views

app_name = "workflow"

urlpatterns = [
    path("photos/<uuid:uuid>/", views.photo, name="photo"),
]
