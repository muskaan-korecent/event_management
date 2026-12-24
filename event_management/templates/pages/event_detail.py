from urllib.parse import quote

import frappe
from frappe.utils import format_date, format_time, sanitize_html

from event_management.event_management.doctype.managed_event.managed_event import (
    get_public_event_booking_options,
    get_published_event,
)


def get_context(context):
    context.no_cache = 1
    context.events_url = "/event_management/events"

    event_name = frappe.form_dict.get("event_name")
    event = get_published_event(event_name) if event_name else None

    if not event:
        context.event = None
        context.title = "Event not found"
        context.http_status_code = 404
        return context

    event.description = sanitize_html(event.description or "", always_sanitize=True)
    event.start_date_display = format_date(event.start_date, "d MMMM yyyy")
    event.start_time_display = format_time(event.start_time, "h:mm a")
    event.end_date_display = format_date(event.end_date, "d MMMM yyyy")
    event.end_time_display = format_time(event.end_time, "h:mm a")
    event.registration_deadline_display = format_date(event.registration_deadline)

    booking_options = get_public_event_booking_options(event_name)
    tickets = booking_options.get("tickets", [])

    context.event = event
    context.tickets = tickets
    context.addons = booking_options.get("addons", [])
    context.is_sold_out = bool(tickets) and all(
        not ticket.unlimited_capacity and (ticket.available_tickets or 0) <= 0
        for ticket in tickets
    )
    context.booking_url = (
        f"/event_management/book-ticket/{quote(event_name, safe='')}"
    )
    context.title = event.event_title
    return context
