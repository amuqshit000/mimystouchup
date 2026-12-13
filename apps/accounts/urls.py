from django.urls import path

from apps.workflow import views as workflow_views

from . import views

app_name = "account"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("enquiries/", views.enquiries, name="enquiries"),
    path("orders/", views.orders, name="orders"),
    path("invoices/", views.invoices, name="invoices"),
    path("requests/<str:reference>/", views.request_detail, name="request_detail"),
    path("invoices/<str:reference>/", views.invoice_detail, name="invoice_detail"),
    path("requests/<str:reference>/cancel/", views.request_cancel, name="request_cancel"),
    path("requests/<str:reference>/quote/accept/", views.quote_accept, name="quote_accept"),
    path("requests/<str:reference>/quote/changes/", views.quote_changes, name="quote_changes"),
    path("requests/<str:reference>/pay/", views.payment_submit, name="payment_submit"),
    path("requests/<str:reference>/review/", views.review_submit, name="review_submit"),
    # Private chat (Phase 4)
    path("messages/", workflow_views.customer_inbox, name="messages"),
    path("messages/<str:reference>/", workflow_views.customer_thread, name="thread"),
    path("messages/<str:reference>/poll/", workflow_views.customer_thread_poll,
         name="thread_poll"),
]
