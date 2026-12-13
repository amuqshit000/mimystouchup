from django.utils.functional import SimpleLazyObject


def cart(request):
    """{{ cart_count }} for the header; only queried when a template uses it."""
    from .cart import cart_count
    from .models import ProductCategory

    return {"cart_count": SimpleLazyObject(lambda: cart_count(request)),
            "ferry_categories": ProductCategory.choices}
