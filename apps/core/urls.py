from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("design-preview/", views.design_preview, name="design_preview"),
    path("design-motion/", views.design_motion, name="design_motion"),
]
