
# Copyright (c) 2026, Muskaan and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.rate_limiter import rate_limit
from frappe.utils import flt, get_datetime

from event_management.event_management.doctype.event_attendee.event_attendee import (
    add_attendee_details,
)


class ManagedEvent(Document):
    pass


def _get_organizer_event_filters():
    if (
        frappe.session.user == "Administrator"
        or "System Manager" in frappe.get_roles()
    ):
        return {}

    return {"organizer": frappe.session.user}


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def get_published_events():
    events = frappe.get_all(
        "Managed Event",
        filters={"event_status": "Published"},
        fields=[
            "name",
            "event_title",
            "description",
            "venue",
            "start_date",
            "start_time",
            "cover_image",
        ],
        order_by="start_date asc, start_time asc",
        limit=50,
    )
    return events


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def get_published_event(name):
    if not name:
        frappe.throw("Event name is required.")

    events = frappe.get_all(
        "Managed Event",
        filters={"name": name, "event_status": "Published"},
        fields=[
            "name",
            "event_title",
            "description",
            "venue",
            "venue_address",
            "start_date",
            "start_time",
            "end_date",
            "end_time",
            "cover_image",
            "event_category",
            "organizer",
            "registration_deadline",
            "maximum_attendees",
            "unlimited_attendees",
        ],
        limit=1,
    )
    return events[0] if events else None


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def get_public_event_booking_options(name):
    if not name:
        frappe.throw("Event name is required.")

    if not frappe.db.exists(
        "Managed Event",
        {"name": name, "event_status": "Published"},
    ):
        frappe.throw("This event is not available for public registration.")

    unlimited_attendees = frappe.db.get_value(
        "Managed Event", name, "unlimited_attendees"
    )
    tickets = frappe.get_all(
        "Event Ticket Type",
        filters={"event": name},
        fields=[
            "name",
            "ticket_name",
            "ticket_price",
            "ticket_capacity",
            "ticket_description",
        ],
        order_by="creation asc",
        limit=100,
    )

    tickets = [ticket for ticket in tickets if ticket.ticket_price and ticket.ticket_price > 0]
    for ticket in tickets:
        ticket.unlimited_capacity = bool(unlimited_attendees)
        if unlimited_attendees:
            ticket.available_tickets = None
            continue

        registered_count = frappe.db.count(
            "Event Registration",
            filters={
                "ticket_type": ticket.name,
                "payment_status": "Paid",
                "registration_status": ["!=", "Cancelled"],
            },
        )
        ticket.available_tickets = max(
            (ticket.ticket_capacity or 0) - registered_count,
            0,
        )

    addons = frappe.get_all(
        "Event Add-on",
        filters={"event": name},
        fields=[
            "name",
            "addon_name",
            "addon_price",
            "available_stock",
            "addon_description",
        ],
        order_by="creation asc",
        limit=100,
    )
    addon_names = [addon.name for addon in addons]

    if addon_names:
        registration_addons = frappe.get_all(
            "Event Registration Add-on",
            filters={
                "addon": ["in", addon_names],
                "parenttype": "Event Registration",
                "parentfield": "addons",
            },
            fields=["addon", "quantity", "parent"],
        )
        registration_names = list(
            {row.parent for row in registration_addons}
        )
        active_registrations = set()

        if registration_names:
            active_registrations = {
                row.name
                for row in frappe.get_all(
                    "Event Registration",
                    filters={
                        "name": ["in", registration_names],
                        "registration_status": ["!=", "Cancelled"],
                    },
                    fields=["name"],
                )
            }

        used_stock = {}
        for row in registration_addons:
            if row.parent in active_registrations:
                used_stock[row.addon] = (
                    used_stock.get(row.addon, 0) + (row.quantity or 0)
                )

        for addon in addons:
            addon.available_stock = max(
                (addon.available_stock or 0) - used_stock.get(addon.name, 0),
                0,
            )

    return {
        "tickets": tickets,
        "addons": addons,
    }


@frappe.whitelist()
def get_organizer_dashboard():
    if frappe.session.user == "Guest":
        frappe.throw("Please log in to view the organizer dashboard.")

    events = frappe.get_all(
        "Managed Event",
        filters=_get_organizer_event_filters(),
        fields=["name", "event_title", "event_status"],
    )

    event_names = [event.name for event in events]

    if not event_names:
        return {
            "total_events": 0,
            "total_registrations": 0,
            "confirmed_registrations": 0,
            "checked_in": 0,
            "total_revenue": 0,
            "monthly_trends": [],
            "recent_registrations": [],
        }

    
    registrations = frappe.get_all(
        "Event Registration",
        filters={"event": ["in", event_names]},
        fields=[
            "name",
            "event",
            "attendee",
            "registration_status",
            "payment_status",
            "total_amount",
            "creation",
        ],
        order_by="creation desc",
    )
    add_attendee_details(registrations)

    total_registrations = len(registrations)
    confirmed = 0
    checked_in = 0
    total_revenue = 0
    monthly_data = {}

    for registration in registrations:
        if registration.registration_status == "Confirmed":
            confirmed += 1

        if registration.registration_status == "Checked In":
            checked_in += 1

        paid = registration.payment_status == "Paid"

        if paid:
            total_revenue += flt(registration.total_amount)

        month = get_datetime(registration.creation).strftime("%b %Y")

        if month not in monthly_data:
            monthly_data[month] = {
                "month": month,
                "registrations": 0,
                "revenue": 0,
            }

        monthly_data[month]["registrations"] += 1

        if paid:
            monthly_data[month]["revenue"] += flt(
                registration.total_amount
            )

    return {
        "total_events": len(events),
        "total_registrations": total_registrations,
        "confirmed_registrations": confirmed,
        "checked_in": checked_in,
        "total_revenue": total_revenue,
        "monthly_trends": list(monthly_data.values()),
        "recent_registrations": registrations[:10],
    }



@frappe.whitelist()
def get_organizer_checkin_report(event=None, checkin_date=None):
    if frappe.session.user == "Guest":
        frappe.throw("Please log in to view the check-in report.")

    checkin_date = frappe.utils.getdate(checkin_date or frappe.utils.nowdate())

    # Get events visible to the logged-in user.
    events = frappe.get_all(
        "Managed Event",
        filters=_get_organizer_event_filters(),
        fields=["name", "event_title"],
        order_by="creation desc",
    )

    event_names = [item.name for item in events]

    if event and event not in event_names:
        frappe.throw("You are not authorized to view this event.")

    if not event_names:
        return {
            "events": [],
            "total_registrations": 0,
            "checked_in": 0,
            "not_checked_in": 0,
            "attendance_percentage": 0,
            "checkin_date": checkin_date,
            "attendees": [],
        }

    filters = {"event": ["in", event_names]}

    if event:
        filters["event"] = event

   
    registrations = frappe.get_all(
        "Event Registration",
        filters=filters,
        fields=[
            "name",
            "event",
            "attendee",
            "registration_status",
            "payment_status",
            "checkin_time",
        ],
        order_by="creation desc",
        limit_page_length=0,
    )
    add_attendee_details(registrations)

    registration_names = [item.name for item in registrations]
    checkins = frappe.get_all(
        "Event Check-in",
        filters={
            "registration": ["in", registration_names],
            "checkin_date": checkin_date,
        },
        fields=["registration", "checkin_time", "gate"],
        limit_page_length=0,
    ) if registration_names else []
    checkins_by_registration = {
        item.registration: item for item in checkins
    }

    for item in registrations:
        checkin = checkins_by_registration.get(item.name)
        if (
            not checkin
            and item.registration_status == "Checked In"
            and item.checkin_time
            and frappe.utils.getdate(item.checkin_time) == checkin_date
        ):
            item.checked_in_for_date = True
            item.checkin_gate = "Unknown (legacy check-in)"
            item.daily_checkin_time = item.checkin_time
        else:
            item.checked_in_for_date = bool(checkin)
            item.checkin_gate = checkin.gate if checkin else None
            item.daily_checkin_time = checkin.checkin_time if checkin else None

    total = len(registrations)

    checked_in = sum(1 for item in registrations if item.checked_in_for_date)

    not_checked_in = total - checked_in

    attendance_percentage = (
        round((checked_in / total) * 100, 2)
        if total else 0
    )

    return {
        "events": events,
        "total_registrations": total,
        "checked_in": checked_in,
        "not_checked_in": not_checked_in,
        "attendance_percentage": attendance_percentage,
        "checkin_date": checkin_date,
        "attendees": registrations,
    }
