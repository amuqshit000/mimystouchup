from django.apps import AppConfig


class FerryConfig(AppConfig):
    name = "apps.ferry"
    label = "ferry"
    verbose_name = "Ferry"

    def ready(self):
        from django.contrib.auth.signals import user_logged_in

        from .cart import merge_guest_cart

        def merge_cart_on_login(sender, request, user, **kwargs):
            if request is not None and hasattr(request, "session"):
                merge_guest_cart(request, user)

        user_logged_in.connect(merge_cart_on_login, dispatch_uid="ferry-merge-cart", weak=False)
