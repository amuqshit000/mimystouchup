from django.utils.functional import SimpleLazyObject


def pending_reviews(request):
    """`pending_reviews` for the staff navigation badge, computed only if a template uses it."""

    def count():
        user = getattr(request, "user", None)
        if not (user and user.is_authenticated and user.is_business_staff):
            return 0
        from .models import Review

        return Review.objects.filter(status=Review.Status.PENDING).count()

    return {"pending_reviews": SimpleLazyObject(count)}
