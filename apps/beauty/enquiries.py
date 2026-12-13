"""Submitting a beauty enquiry: one atomic command, idempotent per form submission."""

from django.utils.translation import gettext as _
from django.utils.translation import override

from apps.core.models import Business
from apps.notifications.outbox import queue_email, staff_recipients
from apps.workflow.models import RequestKind
from apps.workflow.photos import store_photo
from apps.workflow.services import add_system_message, create_request

from .models import Artist, BeautyEnquiry, ServiceRequestLine


def submit_enquiry(*, customer, data: dict, language: str):
    business = Business.objects.get(slug=Business.Slug.TOUCHUP)

    def build(request):
        enquiry = BeautyEnquiry.objects.create(
            request=request,
            event_date=data["event_date"], preferred_start=data["preferred_start"],
            ready_by=data.get("ready_by"), alternate_date=data.get("alternate_date"),
            alternate_start=data.get("alternate_start"), location=data["location"],
            travel_area=data.get("travel_area"),
            venue_name=data.get("venue_name", "") if data.get("travel_area") else "",
            venue_address=data.get("venue_address", "") if data.get("travel_area") else "",
            venue_notes=data.get("venue_notes", "") if data.get("travel_area") else "",
            contact_phone=data["contact_phone"].as_e164, notes=data.get("notes", ""),
            artist=Artist.default(),
        )
        ServiceRequestLine.objects.bulk_create([
            ServiceRequestLine(enquiry=enquiry, service=service, client_count=count,
                               service_name_en=service.name_en, service_name_bn=service.name_bn,
                               starting_price_paisa=service.starting_price_paisa)
            for service, count in data["lines"]
        ])
        for processed in data.get("processed_photos", []):
            store_photo(request=request, processed=processed, uploaded_by=customer,
                        purpose="inspiration")

    def after(request):
        with override(language):
            add_system_message(request.thread, _(
                "Thank you! Your enquiry %(ref)s has been received. Mimy will review the timing "
                "and travel and reply here.") % {"ref": request.reference})
        context = {"reference": request.reference,
                   "action_url": request.get_absolute_url(),
                   "event_date": data["event_date"].isoformat()}
        queue_email(f"enquiry-received:{request.pk}", customer, "enquiry_received", context)
        for staff in staff_recipients():
            queue_email(f"staff-new-request:{request.pk}", staff, "staff_new_request", {
                **context, "customer_name": customer.get_full_name(),
                "business": business.name_en, "action_url": request.get_staff_url()})

    return create_request(kind=RequestKind.BEAUTY, business=business, customer=customer,
                          submission_key=data["submission_key"], language=language,
                          build_detail=build, on_created=after)
