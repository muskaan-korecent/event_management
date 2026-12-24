
# Copyright (c) 2026, Muskaan and contributors
# For license information, please see license.txt

import frappe
import secrets
import pyqrcode
import io
import hmac
import hashlib

from frappe.utils.password import get_encryption_key
from frappe.model.document import Document
from frappe.utils.file_manager import save_file

from event_management.event_management.doctype.event_attendee.event_attendee import (
    add_attendee_details,
)
from event_management.event_management.doctype.event_attendee.api import (
    _get_or_create_current_user_attendee,
)


# QR TOKEN SIGNING AND VERIFICATION

def get_qr_signing_key():
    encryption_key = get_encryption_key()
    if not encryption_key:
        frappe.throw("Frappe encryption key is missing.")

    return encryption_key.encode("utf-8")


def create_signed_qr_token():
    random_token = secrets.token_urlsafe(32)

    signature = hmac.new(
        get_qr_signing_key(),
        random_token.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    return f"{random_token}.{signature}"


def verify_signed_qr_token(token):
    if not token or not isinstance(token, str):
        return False

    try:
        random_token, received_signature = token.split(".", 1)

        if not random_token or not received_signature:
            return False

        expected_signature = hmac.new(
            get_qr_signing_key(),
            random_token.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(
            received_signature,
            expected_signature
        )

    except (ValueError, TypeError):
        return False


class EventRegistration(Document):

    def validate(self):
        self.set_attendee_details()
        self.check_event_status()
        self.check_registration_deadline()
        self.check_ticket_event()
        self.check_ticket_capacity()
        self.check_addon_event()
        self.check_addon_stock()
        self.get_ticket_price()
        self.check_ticket_is_paid()
        self.calculate_total_amount()
        self.generate_qr_token()

    def on_update(self):
        self.generate_paid_qr()

    def on_update_after_submit(self):
        self.generate_paid_qr()

    def generate_paid_qr(self):
        if self.payment_status == "Paid":
            self.generate_qr_image()

    def check_event_status(self):
        status = frappe.db.get_value(
            "Managed Event", self.event, "event_status"
        )

        if status != "Published":
            frappe.throw("You can only register for published events.")

    def check_registration_deadline(self):
        deadline = frappe.db.get_value(
            "Managed Event", self.event, "registration_deadline"
        )

        current_time = frappe.utils.now_datetime()

        if deadline and current_time > deadline:
            frappe.throw("The registration deadline has passed.")

    def check_ticket_event(self):
        ticket_event = frappe.db.get_value(
            "Event Ticket Type", self.ticket_type, "event"
        )

        if ticket_event != self.event:
            frappe.throw("This ticket does not belong to this event.")
    def set_attendee_details(self):
        if not self.attendee:
            return

        attendee = frappe.db.get_value(
            "Event Attendee",
            self.attendee,
            ["attendee_name", "attendee_email", "attendee_phone"],
            as_dict=True,
        )

        if not attendee:
            frappe.throw("Linked Event Attendee does not exist.")

        self.attendee_name = attendee.attendee_name
        self.attendee_email = attendee.attendee_email
        self.attendee_phone = attendee.attendee_phone
    def check_ticket_capacity(self):
        if self.registration_status == "Cancelled":
            return

        ticket = frappe.db.get_value(
            "Event Ticket Type",
            self.ticket_type,
            ["ticket_capacity", "event"],
            as_dict=True,
        )

        if not ticket:
            frappe.throw("Selected ticket type does not exist.")

        if frappe.db.get_value(
            "Managed Event", ticket.event, "unlimited_attendees"
        ):
            return

        capacity = ticket.ticket_capacity
        if capacity is None:
            frappe.throw("Selected ticket type does not exist.")

        existing_count = frappe.db.count(
            "Event Registration",
            filters={
                "ticket_type": self.ticket_type,
                "payment_status": "Paid",
                "registration_status": ["!=", "Cancelled"],
                "name": ["!=", self.name]
            }
        )

        if existing_count >= capacity:
            frappe.throw("Sorry, this ticket type is sold out.")

    def check_ticket_is_paid(self):
        if not self.ticket_price or self.ticket_price <= 0:
            frappe.throw("Free tickets cannot be booked.")

    def check_addon_event(self):
        for row in self.addons:
            addon_event = frappe.db.get_value(
                "Event Add-on", row.addon, "event"
            )

            if addon_event != self.event:
                frappe.throw("This add-on does not belong to this event.")

    # CHECK ADD-ON STOCK

    def check_addon_stock(self):
        addon_quantities = {}

        for row in self.addons:
            try:
                quantity = int(row.quantity)
            except (TypeError, ValueError):
                frappe.throw("Please enter a valid add-on quantity.")

            if quantity < 1:
                frappe.throw("Add-on quantity must be at least 1.")

            row.quantity = quantity

            addon_quantities[row.addon] = (
                addon_quantities.get(row.addon, 0) + quantity
            )

        for addon_name in sorted(addon_quantities):
            available_stock = frappe.db.get_value(
                "Event Add-on",
                addon_name,
                "available_stock"
            )

            if available_stock is None:
                frappe.throw("Selected add-on does not exist.")

            used_stock = frappe.get_all(
                "Event Registration Add-on",
                filters={
                    "addon": addon_name,
                    "parenttype": "Event Registration",
                    "parentfield": "addons"
                },
                fields=["parent", "quantity"]
            )

            already_used = 0

            for stock_row in used_stock:
                if stock_row.parent == self.name:
                    continue

                registration_status = frappe.db.get_value(
                    "Event Registration",
                    stock_row.parent,
                    "registration_status"
                )

                if registration_status != "Cancelled":
                    already_used += stock_row.quantity or 0

            requested_quantity = addon_quantities[addon_name]

            if already_used + requested_quantity > available_stock:
                frappe.throw(
                    "Sorry, not enough stock available for add-on: "
                    + addon_name
                )

    def get_ticket_price(self):
        self.ticket_price = frappe.db.get_value(
            "Event Ticket Type", self.ticket_type, "ticket_price"
        )

    def calculate_total_amount(self):
        addon_total = 0

        for row in self.addons:
            price = frappe.db.get_value(
                "Event Add-on", row.addon, "addon_price"
            )

            if price is None:
                frappe.throw("Invalid add-on selected.")

            quantity = row.quantity or 1

            row.amount = price * quantity
            addon_total = addon_total + row.amount

        self.addon_amount = addon_total
        self.total_amount = (self.ticket_price or 0) + addon_total

    # GENERATE SIGNED QR TOKEN

    def generate_qr_token(self):
        if not verify_signed_qr_token(self.qr_code_token):
            self.qr_code_token = create_signed_qr_token()
            self.qr_code = None

    # GENERATE QR IMAGE

    def generate_qr_image(self):
        if not self.qr_code_token:
            return

        if self.qr_code:
            return

        qr = pyqrcode.create(self.qr_code_token)

        image_buffer = io.BytesIO()

        qr.png(image_buffer, scale=6)

        file_doc = save_file(
            fname="event-ticket-" + self.name + ".png",
            content=image_buffer.getvalue(),
            dt=self.doctype,
            dn=self.name,
            is_private=1,
            df="qr_code"
        )

        self.qr_code = file_doc.file_url

        self.db_set(
            "qr_code",
            file_doc.file_url,
            update_modified=False
        )


# QR CODE CHECK-IN

def _require_gate_staff():
    if frappe.session.user == "Guest":
        frappe.throw(
            "Sign in with a user assigned the Gate Staff role to check in attendees."
        )

    assigned_roles = frappe.get_all(
        "Has Role",
        {
            "parent": frappe.session.user,
            "parenttype": "User",
        },
        pluck="role",
    )
    if not any(
        isinstance(role, str) and role.casefold() == "gate staff"
        for role in assigned_roles
    ):
        frappe.throw("The signed-in user is not assigned the Gate Staff role.")


@frappe.whitelist()
def check_in_with_qr(token, gate_name=None):
    _require_gate_staff()

    if not token:
        frappe.throw("QR code token is missing.")

    # Verify the signature before looking up the registration
    if not verify_signed_qr_token(token):
        frappe.throw("Invalid QR code signature.")

    registration_name = frappe.db.get_value(
        "Event Registration",
        {"qr_code_token": token},
        "name"
    )

    if not registration_name:
        frappe.throw("Invalid QR code.")

    registration = frappe.get_doc(
        "Event Registration",
        registration_name
    )

    checkin = _record_daily_checkin(registration, gate_name)

    attendee = frappe.db.get_value(
        "Event Attendee",
        registration.attendee,
        ["attendee_name", "attendee_email"],
        as_dict=True
    )
    return {
        "attendee_name": attendee.attendee_name if attendee else None,
        "attendee_email": attendee.attendee_email if attendee else None,
        "registration_id": registration.name,
        "event": registration.event,
        "ticket_type": registration.ticket_type,
        "payment_status": registration.payment_status,
        "registration_status": "Checked In",
        "checkin_date": checkin.checkin_date,
        "checkin_time": checkin.checkin_time,
        "gate": checkin.gate,
    }


def _record_daily_checkin(registration, gate_name):
    gate_name = (gate_name or "").strip()
    if not gate_name:
        frappe.throw("Enter the gate name before checking in.")
    if len(gate_name) > 140:
        frappe.throw("Gate name cannot be longer than 140 characters.")

    if registration.payment_status != "Paid":
        frappe.throw("Payment must be completed before check-in.")

    if registration.registration_status not in ["Confirmed", "Checked In"]:
        frappe.throw("This attendee is not eligible for check-in.")

    event = frappe.db.get_value(
        "Managed Event",
        registration.event,
        ["start_date", "end_date"],
        as_dict=True,
    )
    if not event:
        frappe.throw("The event for this registration could not be found.")

    checkin_time = frappe.utils.now_datetime()
    checkin_date = frappe.utils.getdate(checkin_time)
    if (
        event.start_date
        and checkin_date < frappe.utils.getdate(event.start_date)
    ) or (
        event.end_date
        and checkin_date > frappe.utils.getdate(event.end_date)
    ):
        frappe.throw("Check-in is only available during the event dates.")

    frappe.db.get_value(
        "Event Registration",
        registration.name,
        "name",
        for_update=True,
    )

    existing = frappe.db.get_value(
        "Event Check-in",
        {
            "registration": registration.name,
            "checkin_date": checkin_date,
        },
        ["name", "gate"],
        as_dict=True,
    )
    if existing:
        gate = f" at {existing.gate}" if existing.gate else ""
        frappe.throw(f"This attendee has already checked in today{gate}.")

    if (
        registration.registration_status == "Checked In"
        and registration.checkin_time
        and frappe.utils.getdate(registration.checkin_time) == checkin_date
    ):
        frappe.throw(
            "This attendee was already checked in today before daily check-in tracking was enabled."
        )

    frappe.get_doc(
        {
            "doctype": "Event Check-in",
            "registration": registration.name,
            "event": registration.event,
            "attendee": registration.attendee,
            "checkin_date": checkin_date,
            "checkin_time": checkin_time,
            "gate": gate_name,
            "checked_in_by": frappe.session.user,
        }
    ).insert(ignore_permissions=True)

    frappe.db.set_value(
        "Event Registration",
        registration.name,
        {
            "registration_status": "Checked In",
            "checkin_time": checkin_time,
        },
        update_modified=True,
    )
    return frappe._dict(
        checkin_date=checkin_date,
        checkin_time=checkin_time,
        gate=gate_name,
    )



@frappe.whitelist()
def search_attendees_for_checkin(search_text):
    _require_gate_staff()

    if not search_text:
        frappe.throw("Please enter an attendee name or email.")

    search_text = search_text.strip()

    if len(search_text) < 2:
        frappe.throw("Please enter at least 2 characters.")

    attendees = frappe.get_all(
        "Event Attendee",
        or_filters=[
            ["attendee_name", "like", f"%{search_text}%"],
            ["attendee_email", "like", f"%{search_text}%"]
        ],
        fields=["name"],
        limit=100
    )

    attendee_names = [attendee.name for attendee in attendees]

    if not attendee_names:
        return []

    registrations = frappe.get_all(
        "Event Registration",
        filters={
            "registration_status": ["in", ["Confirmed", "Checked In"]],
            "attendee": ["in", attendee_names]
        },
        fields=[
            "name",
            "attendee",
            "registration_status",
            "payment_status",
            "event",
            "checkin_time",
        ],
        limit=20
    )

    checkin_date = frappe.utils.getdate()
    checkins = frappe.get_all(
        "Event Check-in",
        filters={
            "registration": ["in", [row.name for row in registrations]],
            "checkin_date": checkin_date,
        },
        fields=["registration", "gate", "checkin_time"],
        limit_page_length=0,
    ) if registrations else []
    checkins_by_registration = {
        row.registration: row for row in checkins
    }

    for row in registrations:
        checkin = checkins_by_registration.get(row.name)
        if (
            not checkin
            and row.registration_status == "Checked In"
            and row.checkin_time
            and frappe.utils.getdate(row.checkin_time) == checkin_date
        ):
            row.checked_in_today = True
            row.checkin_gate_today = "Unknown (legacy check-in)"
        else:
            row.checked_in_today = bool(checkin)
            row.checkin_gate_today = checkin.gate if checkin else None
        row.checkin_time_today = (
            checkin.checkin_time
            if checkin
            else row.checkin_time if row.checked_in_today else None
        )

    return add_attendee_details(registrations)


# MANUAL CHECK-IN

@frappe.whitelist()
def manual_checkin(registration_name, gate_name=None):
    _require_gate_staff()

    if not registration_name:
        frappe.throw("Registration ID is missing.")

    registration = frappe.get_doc(
        "Event Registration",
        registration_name
    )

    return _record_daily_checkin(registration, gate_name)


@frappe.whitelist()
def get_my_registrations():
    current_attendee = _get_or_create_current_user_attendee()
    current_email = (current_attendee.attendee_email or "").strip().casefold()
    attendees = frappe.get_all(
        "Event Attendee",
        filters={"attendee_email": ["like", f"%{current_email}%"]},
        fields=["name", "attendee_email"],
        limit_page_length=0,
    )
    attendee_names = [
        attendee.name
        for attendee in attendees
        if (attendee.attendee_email or "").strip().casefold() == current_email
    ]

    or_filters = [["owner", "=", frappe.session.user]]
    if attendee_names:
        or_filters.append(["attendee", "in", attendee_names])

    registrations = frappe.get_all(
        "Event Registration",
        or_filters=or_filters,
        fields=[
            "name",
            "event",
            "attendee",
            "ticket_type",
            "registration_status",
            "payment_status",
            "total_amount",
            "creation",
            "qr_code_token",
        ],
        order_by="creation desc",
    )
    registrations = add_attendee_details(registrations)
    event_names = list({
        registration.event
        for registration in registrations
        if registration.get("event")
    })
    events_by_name = {}
    if event_names:
        events = frappe.get_all(
            "Managed Event",
            filters={"name": ["in", event_names]},
            fields=["name", "start_date", "start_time"],
        )
        events_by_name = {event.name: event for event in events}

    now = frappe.utils.now_datetime()
    for registration in registrations:
        registration.has_qr_code = (
            registration.payment_status == "Paid"
            and bool(registration.qr_code_token)
        )
        event = events_by_name.get(registration.get("event"))
        registration.can_cancel = (
            registration.get("registration_status") not in ["Cancelled", "Checked In"]
            and bool(event and event.start_date and event.start_time)
            and now < frappe.utils.get_datetime(
                f"{event.start_date} {event.start_time}"
            )
        )
        registration.pop("qr_code_token", None)
    return registrations


@frappe.whitelist()
def cancel_my_registration(registration_name):
    current_attendee = _get_or_create_current_user_attendee()
    if not registration_name:
        frappe.throw("Registration ID is missing.")

    registration = frappe.get_doc(
        "Event Registration",
        registration_name
    )
    attendee_email = frappe.db.get_value(
        "Event Attendee",
        registration.attendee,
        "attendee_email",
    )
    current_email = current_attendee.attendee_email.strip().casefold()
    owns_attendee_ticket = (
        registration.owner == frappe.session.user
        or (
            attendee_email
            and attendee_email.strip().casefold() == current_email
        )
    )
    if not owns_attendee_ticket:
        frappe.throw("You are not authorized to cancel this registration.")

    # Check current status
    if registration.registration_status == "Checked In":
        frappe.throw("A checked-in ticket cannot be cancelled.")

    if registration.registration_status == "Cancelled":
        frappe.throw("This registration is already cancelled.")

    # Get event schedule
    event = frappe.db.get_value(
        "Managed Event",
        registration.event,
        ["start_date", "start_time"],
        as_dict=True
    )

    if not event or not event.start_date or not event.start_time:
        frappe.throw("Event start date or time is missing.")

    event_start = frappe.utils.get_datetime(
        f"{event.start_date} {event.start_time}"
    )

    if frappe.utils.now_datetime() >= event_start:
        frappe.throw("Registration cannot be cancelled after the event starts.")

    # Cancel registration and invalidate QR token
    try:
        frappe.db.set_value(
            "Event Registration",
            registration_name,
            {
                "registration_status": "Cancelled",
                "qr_code_token": None,
                "qr_code": None
            }
        )
    except Exception:
        frappe.log_error(
            title="Registration cancellation failed",
            message=frappe.get_traceback(),
        )
        frappe.throw("Could not cancel registration. Please try again.")
