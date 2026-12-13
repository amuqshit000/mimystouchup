from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST

from apps.accounts.models import Role, User
from apps.accounts.permissions import owner_required, staff_required
from apps.audit.models import AuditEvent
from apps.beauty.models import GalleryItem, Reservation, Service
from apps.ferry.models import Product

# Content edited in the system admin: (title, note, admin list to open).
SECTIONS = {
    "services": (gettext_lazy("Services"), gettext_lazy("Edited in the system admin"),
                 "admin:beauty_service_changelist"),
    "portfolio": (gettext_lazy("Portfolio"), gettext_lazy("Edited in the system admin"),
                  "admin:beauty_galleryitem_changelist"),
    "catalogue": (gettext_lazy("Catalogue"), gettext_lazy("Edited in the system admin"),
                  "admin:ferry_product_changelist"),
}


@staff_required
def overview(request):
    return render(request, "dashboard/overview.html", {
        "sections": SECTIONS,
        "stats": [
            (_("Published services"), Service.objects.published().count()),
            (_("Portfolio photos"), GalleryItem.objects.published().count()),
            (_("Listed Ferry products"), Product.objects.listed().count()),
            (_("Customers"), User.objects.filter(role=Role.CUSTOMER).count()),
            (_("Active calendar blocks"),
             Reservation.objects.filter(is_active=True, kind=Reservation.Kind.BLOCK).count()),
        ],
    })


@staff_required
def section(request, slug):
    if slug not in SECTIONS:
        raise Http404
    return redirect(SECTIONS[slug][2])


@staff_required
def help_page(request):
    return render(request, "dashboard/help.html", {"sections": SECTIONS})


@owner_required
def roles(request):
    return render(request, "dashboard/roles.html", {
        "sections": SECTIONS,
        "staff": User.objects.exclude(role=Role.CUSTOMER).order_by("role", "email"),
        "customers": User.objects.filter(role=Role.CUSTOMER).order_by("-date_joined")[:50],
        "roles": Role.choices,
        "events": AuditEvent.objects.filter(action="user.role_changed")
        .select_related("actor")[:20],
    })


@owner_required
@require_POST
def change_role(request, pk):
    new_role = request.POST.get("role")
    if new_role not in Role.values:
        messages.error(request, _("Choose a valid role."))
        return redirect("dashboard:roles")
    with transaction.atomic():
        user = get_object_or_404(User.objects.select_for_update(), pk=pk)
        if user.pk == request.user.pk:
            messages.error(request, _("You can't change your own role."))
            return redirect("dashboard:roles")
        old_role = user.role
        if old_role != new_role:
            user.role = new_role
            user.save(update_fields=["role", "is_staff"])
            AuditEvent.record(request, "user.role_changed", user,
                              before={"role": old_role}, after={"role": new_role})
            messages.success(request, _("Role updated for %(email)s.") % {"email": user.email})
    return redirect("dashboard:roles")
