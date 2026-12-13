from django.utils.functional import SimpleLazyObject


def pending_payments(request):
    """`pending_payments` for the staff navigation badge, computed only if a template uses it."""

    def count():
        user = getattr(request, "user", None)
        if not (user and user.is_authenticated and user.is_business_staff):
            return 0
        from .models import Payment

        return Payment.objects.filter(status=Payment.Status.PENDING).count()

    return {"pending_payments": SimpleLazyObject(count)}
