from django.urls import path

from . import views

app_name = "ferry"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("products/<slug:slug>/", views.product_detail, name="product_detail"),
    path("products/<slug:slug>/add/", views.cart_add, name="cart_add"),
    path("cart/", views.cart, name="cart"),
    path("cart/update/", views.cart_update, name="cart_update"),
    path("cart/share/", views.cart_share, name="cart_share"),
    path("cart/quote/", views.quote_request, name="quote_request"),
    path("checkout/", views.checkout, name="checkout"),
    path("checkout/review/", views.checkout_review, name="checkout_review"),
    path("policies/", views.policies, name="policies"),
    path("requests/<str:reference>/share/", views.share, name="share"),
]
