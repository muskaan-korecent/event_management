import base64
import hashlib
import hmac

import frappe

from event_management.event_management.doctype.event_attendee.api import (
	_get_or_create_current_user_attendee,
)
from event_management.event_management.doctype.event_registration.event_registration import (
	verify_signed_qr_token,
)


def _defer_registration_email_notifications(registration):
	notifications = frappe.get_all(
		"Notification",
		filters={
			"enabled": 1,
			"document_type": "Event Registration",
			"channel": "Email",
			"event": ["in", ["New", "Save", "Submit"]],
		},
		fields=["name"],
	)
	registration.flags.notifications_executed = [
		notification.name for notification in notifications
	]


def _queue_paid_registration_emails(registration):
	if registration.ticket_email_sent:
		return

	notifications = frappe.get_all(
		"Notification",
		filters={
			"enabled": 1,
			"document_type": "Event Registration",
			"channel": "Email",
			"event": ["in", ["New", "Save", "Submit"]],
		},
		fields=["name"],
	)
	for notification in notifications:
		frappe.get_doc("Notification", notification.name).queue_send(registration)

	if notifications:
		registration.db_set("ticket_email_sent", 1, update_modified=False)


def _lock_and_check_ticket_capacity(registrations):
	ticket_types = sorted({row.ticket_type for row in registrations})
	for ticket_type in ticket_types:
		frappe.db.get_value(
			"Event Ticket Type",
			ticket_type,
			"name",
			for_update=True,
		)
		ticket = frappe.db.get_value(
			"Event Ticket Type",
			ticket_type,
			["ticket_capacity", "event"],
			as_dict=True,
		)
		if not ticket:
			frappe.throw("Selected ticket type does not exist.")
		if frappe.db.get_value(
			"Managed Event", ticket.event, "unlimited_attendees"
		):
			continue

		capacity = ticket.ticket_capacity
		paid_count = frappe.db.count(
			"Event Registration",
			filters={
				"ticket_type": ticket_type,
				"payment_status": "Paid",
				"registration_status": ["!=", "Cancelled"],
			},
		)
		requested_count = sum(
			1
			for row in registrations
			if row.ticket_type == ticket_type and row.payment_status != "Paid"
		)
		if capacity is None or paid_count + requested_count > capacity:
			frappe.throw("Sorry, not enough tickets are available for this booking.")


@frappe.whitelist()
def register_for_event(attendee=None, event=None, ticket_type=None, addons=None, attendee_details=None):
	_get_or_create_current_user_attendee()

	if attendee_details:
		if isinstance(attendee_details, str):
			attendee_details = frappe.parse_json(attendee_details)
		if not isinstance(attendee_details, dict):
			frappe.throw("Invalid attendee details.")

		attendee_name = (attendee_details.get("attendee_name") or "").strip()
		attendee_email = (attendee_details.get("attendee_email") or "").strip()
		attendee_phone = (attendee_details.get("attendee_phone") or "").strip()

		if not attendee_name:
			frappe.throw("Please enter the attendee name.")
		if not attendee_email:
			frappe.throw("Please enter the attendee email address.")

		existing = frappe.get_all(
			"Event Attendee",
			fields=["name", "attendee_email"],
			limit_page_length=0,
		)
		for record in existing:
			if (record.attendee_email or "").strip().casefold() == attendee_email.casefold():
				attendee = record.name
				break

		if not attendee:
			attendee_doc = frappe.get_doc(
				{
					"doctype": "Event Attendee",
					"attendee_name": attendee_name,
					"attendee_email": attendee_email,
					"attendee_phone": attendee_phone,
				}
			)
			attendee_doc.insert(ignore_permissions=True)
			attendee = attendee_doc.name

	if not attendee or not event or not ticket_type:
		frappe.throw("Choose an event and ticket before registering.")

	if isinstance(addons, str):
		addons = frappe.parse_json(addons)

	if addons is None:
		addons = []

	if not isinstance(addons, list):
		frappe.throw("Invalid add-on selection.")

	if not frappe.db.exists("Event Attendee", attendee):
		frappe.throw("Register your attendee details before booking an event.")

	registration = frappe.get_doc(
		{
			"doctype": "Event Registration",
			"attendee": attendee,
			"event": event,
			"ticket_type": ticket_type,
			"registration_status": "Confirmed",
			"payment_status": "Pending",
			"addons": addons,
		}
	)
	_defer_registration_email_notifications(registration)
	registration.insert(ignore_permissions=True)
	registration.submit()

	if not registration.qr_code:
		registration.generate_qr_image()

	return {
		"name": registration.name,
	}


def _ensure_registration_qr(registration):
	registration.generate_qr_token()
	if not registration.qr_code_token:
		frappe.throw("Could not create a QR code for this registration.")
	registration.db_set(
		"qr_code_token",
		registration.qr_code_token,
		update_modified=False,
	)
	registration.generate_qr_image()


def _get_or_create_booking_attendee(details):
	name = (details.get("attendee_name") or "").strip()
	email = (details.get("attendee_email") or "").strip()
	phone = (details.get("attendee_phone") or "").strip()
	if not name:
		frappe.throw("Please enter a name for every attendee.")
	if not email:
		frappe.throw("Please enter an email address for every attendee.")

	existing = frappe.get_all(
		"Event Attendee",
		fields=["name", "attendee_email"],
		filters={
			"attendee_email": ["like", f"%{email}%"],
		},
		order_by="creation asc",
		limit_page_length=0,
	)
	normalized_email = email.strip().casefold()
	for attendee in existing:
		attendee_email = (attendee.attendee_email or "").strip().casefold()
		if attendee_email == normalized_email:
			return attendee.name

	attendee = frappe.get_doc(
		{
			"doctype": "Event Attendee",
			"attendee_name": name,
			"attendee_email": email,
			"attendee_phone": phone,
		}
	)
	attendee.insert(ignore_permissions=True)
	return attendee.name


def _get_registration_names(registration_names):
	if isinstance(registration_names, str):
		registration_names = frappe.parse_json(registration_names)
	if (
		not isinstance(registration_names, list)
		or not registration_names
		or len(registration_names) > 20
		or any(not isinstance(name, str) or not name.strip() for name in registration_names)
		or len(set(registration_names)) != len(registration_names)
	):
		frappe.throw("Invalid registration selection.")
	return registration_names


def _get_registrations_by_names(registration_names, fields):
	names = _get_registration_names(registration_names)
	registrations = frappe.get_all(
		"Event Registration",
		filters={"name": ["in", names]},
		fields=fields,
	)
	registrations_by_name = {registration.name: registration for registration in registrations}
	if len(registrations_by_name) != len(names):
		frappe.throw("One or more registrations were not found.")
	return [registrations_by_name[name] for name in names]


def _owns_ticket_group(registrations, current_attendee):
	return bool(registrations) and (
		all(row.get("owner") == frappe.session.user for row in registrations)
		or (
			len(registrations) == 1
			and registrations[0].get("attendee") == current_attendee.name
		)
	)


@frappe.whitelist()
def create_ticket_group(event=None, ticket_type=None, attendees=None):
	_get_or_create_current_user_attendee()

	if not event or not ticket_type:
		frappe.throw("Choose an event and ticket type before booking.")

	if isinstance(attendees, str):
		attendees = frappe.parse_json(attendees)
	if not isinstance(attendees, list) or not attendees:
		frappe.throw("Add at least one attendee to the booking.")
	if len(attendees) > 20:
		frappe.throw("A booking cannot contain more than 20 tickets.")
	if any(not isinstance(row, dict) for row in attendees):
		frappe.throw("Invalid attendee details.")
	if any(not isinstance(row.get("addons", []), list) for row in attendees):
		frappe.throw("Invalid add-on selection.")

	event_doc = frappe.db.get_value(
		"Managed Event",
		event,
		["event_status", "registration_deadline", "unlimited_attendees"],
		as_dict=True,
	)
	if not event_doc or event_doc.event_status != "Published":
		frappe.throw("You can only book tickets for published events.")
	if (
		event_doc.registration_deadline
		and frappe.utils.now_datetime() > event_doc.registration_deadline
	):
		frappe.throw("The registration deadline has passed.")

	ticket = frappe.db.get_value(
		"Event Ticket Type",
		ticket_type,
		["event", "ticket_capacity", "ticket_price"],
		as_dict=True,
	)
	if not ticket or ticket.event != event:
		frappe.throw("This ticket does not belong to this event.")
	if not ticket.ticket_price or ticket.ticket_price <= 0:
		frappe.throw("Free tickets cannot be booked.")

	registered_count = frappe.db.count(
		"Event Registration",
		filters={
			"ticket_type": ticket_type,
			"payment_status": "Paid",
			"registration_status": ["!=", "Cancelled"],
		},
	)
	if (
		not event_doc.unlimited_attendees
		and registered_count + len(attendees) > (ticket.ticket_capacity or 0)
	):
		frappe.throw("Sorry, not enough tickets are available for this booking.")

	addon_names = set()
	for row in attendees:
		for addon in row.get("addons", []):
			if not isinstance(addon, dict) or not addon.get("addon"):
				frappe.throw("Invalid add-on selection.")
			addon_names.add(addon["addon"])

	addon_details = {}
	for addon_name in sorted(addon_names):
		frappe.db.get_value(
			"Event Add-on",
			addon_name,
			"name",
			for_update=True,
		)
		addon = frappe.db.get_value(
			"Event Add-on",
			addon_name,
			["event", "addon_price"],
			as_dict=True,
		)
		if not addon or addon.event != event:
			frappe.throw("This add-on does not belong to this event.")
		addon_details[addon_name] = addon

	total_amount = 0
	created_registrations = []

	for row in attendees:
		attendee_name = _get_or_create_booking_attendee(row)
		registration = frappe.get_doc(
			{
				"doctype": "Event Registration",
				"attendee": attendee_name,
				"event": event,
				"ticket_type": ticket_type,
				"registration_status": "Pending",
				"payment_status": "Pending",
				"addons": row.get("addons", []),
			}
		)
		_defer_registration_email_notifications(registration)
		registration.insert(ignore_permissions=True)
		registration.submit()
		total_amount += registration.total_amount or 0
		created_registrations.append(registration)

	if total_amount <= 0:
		frappe.throw("Ticket bookings must have a positive total amount.")

	return {
		"registration_names": [registration.name for registration in created_registrations],
		"total_tickets": len(attendees),
		"total_amount": total_amount,
	}


@frappe.whitelist()
def create_ticket_payment_order(registration_names):
	current_attendee = _get_or_create_current_user_attendee()

	registrations = _get_registrations_by_names(
		registration_names,
		fields=[
			"name",
			"owner",
			"attendee",
			"ticket_type",
			"registration_status",
			"payment_status",
			"total_amount",
			"event",
		],
	)
	if not _owns_ticket_group(registrations, current_attendee):
		frappe.throw("You are not authorized to pay for this booking.")
	if any(
		row.registration_status not in ["Pending", "Confirmed"]
		or row.payment_status != "Pending"
		for row in registrations
	):
		frappe.throw("This booking is not awaiting payment.")
	if len({row.ticket_type for row in registrations}) != 1:
		frappe.throw("A payment booking must contain one ticket type.")

	amount = round(sum(float(row.total_amount or 0) for row in registrations) * 100)
	if amount <= 0:
		frappe.throw("This booking does not require a payment.")

	settings = frappe.get_doc("Razorpay Settings")
	if not settings.api_key or not settings.get_password(
		fieldname="api_secret", raise_exception=False
	):
		frappe.throw("Razorpay is not configured. Please contact the event organizer.")
	settings.validate_transaction_currency("INR")

	order = settings.get_client().order.create(
		{
			"amount": amount,
			"currency": "INR",
			"payment_capture": 0,
		}
	)
	if not order.get("id"):
		frappe.throw("Razorpay did not return a payment order.")

	for registration in registrations:
		frappe.db.set_value(
			"Event Registration",
			registration.name,
			"razorpay_order_id",
			order["id"],
			update_modified=False,
		)

	return {
		"order_id": order["id"],
		"key_id": settings.api_key,
		"amount": amount,
		"currency": "INR",
		"event": frappe.db.get_value(
			"Managed Event", registrations[0].event, "event_title"
		)
		if registrations[0].get("event")
		else "",
		"prefill": {
			"name": current_attendee.attendee_name or "",
			"email": current_attendee.attendee_email or "",
			"contact": current_attendee.attendee_phone or "",
		},
	}


@frappe.whitelist()
def verify_ticket_payment(
	registration_names,
	razorpay_order_id,
	razorpay_payment_id,
	razorpay_signature,
):
	current_attendee = _get_or_create_current_user_attendee()

	registrations = _get_registrations_by_names(
		registration_names,
		fields=[
			"name",
			"owner",
			"attendee",
			"ticket_type",
			"registration_status",
			"payment_status",
			"razorpay_order_id",
			"total_amount",
		],
	)
	if not _owns_ticket_group(registrations, current_attendee):
		frappe.throw("You are not authorized to confirm this payment.")
	if any(row.razorpay_order_id != razorpay_order_id for row in registrations):
		frappe.throw("This payment order does not belong to the booking.")
	if any(
		row.registration_status not in ["Pending", "Confirmed"]
		or row.payment_status not in ["Pending", "Paid"]
		for row in registrations
	):
		frappe.throw("This booking cannot be confirmed.")
	if len({row.ticket_type for row in registrations}) != 1:
		frappe.throw("A payment booking must contain one ticket type.")
	if any(row.payment_status == "Paid" for row in registrations) and not all(
		row.payment_status == "Paid" for row in registrations
	):
		frappe.throw("This booking has an inconsistent payment status.")

	settings = frappe.get_doc("Razorpay Settings")
	api_secret = settings.get_password(
		fieldname="api_secret", raise_exception=False
	)
	if not settings.api_key or not api_secret:
		frappe.throw("Razorpay is not configured. Please contact the event organizer.")

	signature_payload = f"{razorpay_order_id}|{razorpay_payment_id}".encode("utf-8")
	expected_signature = hmac.new(
		api_secret.encode("utf-8"), signature_payload, hashlib.sha256
	).hexdigest()
	if not hmac.compare_digest(expected_signature, razorpay_signature or ""):
		frappe.throw(
			"Razorpay payment signature verification failed.",
			exc=frappe.PermissionError,
		)

	client = settings.get_client()
	payment = client.payment.fetch(razorpay_payment_id)
	expected_amount = round(
		sum(float(row.total_amount or 0) for row in registrations) * 100
	)
	already_paid = all(row.payment_status == "Paid" for row in registrations)
	if (
		payment.get("order_id") != razorpay_order_id
		or payment.get("amount") != expected_amount
		or payment.get("currency") != "INR"
		or payment.get("status") != ("captured" if already_paid else "authorized")
	):
		frappe.throw("Razorpay has not authorized the full payment for this booking.")
	if already_paid:
		return

	_lock_and_check_ticket_capacity(registrations)

	captured_payment = client.payment.capture(
		razorpay_payment_id,
		expected_amount,
		{"currency": "INR"},
	)
	if (
		captured_payment.get("status") != "captured"
		or captured_payment.get("order_id") != razorpay_order_id
		or captured_payment.get("amount") != expected_amount
		or captured_payment.get("currency") != "INR"
	):
		frappe.throw("Razorpay could not capture the full payment for this booking.")

	for row in registrations:
		registration = frappe.get_doc("Event Registration", row.name)
		registration.payment_status = "Paid"
		registration.registration_status = "Confirmed"
		registration.save(ignore_permissions=True)
		_ensure_registration_qr(registration)
		_queue_paid_registration_emails(registration)


@frappe.whitelist()
def get_ticket_group_details(registration_names):
	current_attendee = _get_or_create_current_user_attendee()

	registrations = _get_registrations_by_names(
		registration_names,
		fields=[
			"name",
			"owner",
			"attendee",
			"event",
			"ticket_type",
			"registration_status",
			"payment_status",
			"ticket_price",
			"total_amount",
			"qr_code",
			"qr_code_token",
		],
	)
	if not _owns_ticket_group(registrations, current_attendee):
		frappe.throw("You are not authorized to view this booking.")

	for row in registrations:
		if row.payment_status == "Paid" and (
			not row.qr_code_token or not row.qr_code
		):
			registration_doc = frappe.get_doc(
				"Event Registration", row.name
			)
			_ensure_registration_qr(registration_doc)
			row.qr_code_token = registration_doc.qr_code_token
			row.qr_code = registration_doc.qr_code

	tickets = []
	for registration in registrations:
		attendee = frappe.db.get_value(
			"Event Attendee",
			registration.attendee,
			["attendee_name", "attendee_email"],
			as_dict=True,
		)
		tickets.append(
			{
				"name": registration.name,
				"attendee_name": attendee.attendee_name if attendee else "",
				"ticket_type": frappe.db.get_value(
					"Event Ticket Type", registration.ticket_type, "ticket_name"
				),
				"registration_status": registration.registration_status,
				"payment_status": registration.payment_status,
				"ticket_price": registration.ticket_price,
				"total_amount": registration.total_amount,
				"has_qr_code": (
					registration.payment_status == "Paid"
					and bool(registration.qr_code_token)
				),
			}
		)

	return {
		"event": frappe.db.get_value(
			"Managed Event", registrations[0].event, "event_title"
		),
		"ticket_type": frappe.db.get_value(
			"Event Ticket Type", registrations[0].ticket_type, "ticket_name"
		),
		"total_tickets": len(registrations),
		"total_amount": sum(row.total_amount or 0 for row in registrations),
		"payment_status": (
			"Paid"
			if all(row.payment_status == "Paid" for row in registrations)
			else "Pending"
		),
		"tickets": tickets,
	}


@frappe.whitelist()
def mark_ticket_group_paid(registration_names):
	roles = frappe.get_roles()
	if not {"System Manager", "Event Organizer"}.intersection(roles):
		frappe.throw("Only event organizers can confirm group payment.")

	registrations = _get_registrations_by_names(
		registration_names,
		fields=["name", "event", "ticket_type", "registration_status", "payment_status"],
	)
	if any(
		row.registration_status not in ["Pending", "Confirmed", "Checked In"]
		for row in registrations
	):
		frappe.throw("Cancelled tickets cannot be marked as paid.")

	if "System Manager" not in roles:
		for row in registrations:
			organizer = frappe.db.get_value(
				"Managed Event", row.event, "organizer"
			)
			if organizer != frappe.session.user:
				frappe.throw("You are not authorized to update this booking.")

	_lock_and_check_ticket_capacity(registrations)

	for row in registrations:
		if row.payment_status == "Paid" and row.registration_status in [
			"Confirmed",
			"Checked In",
		]:
			continue
		registration = frappe.get_doc("Event Registration", row.name)
		registration.payment_status = "Paid"
		if registration.registration_status == "Pending":
			registration.registration_status = "Confirmed"
		registration.save(ignore_permissions=True)
		_ensure_registration_qr(registration)
		_queue_paid_registration_emails(registration)


@frappe.whitelist()
def get_ticket_details(registration_name):
	current_attendee = _get_or_create_current_user_attendee()
	if not registration_name:
		frappe.throw("Registration ID is missing.")

	registration = frappe.get_doc("Event Registration", registration_name)

	attendee = frappe.db.get_value(
		"Event Attendee",
		registration.attendee,
		["attendee_name", "attendee_email", "attendee_phone"],
		as_dict=True,
	)
	owns_attendee_ticket = (
		registration.owner == frappe.session.user
		or (
			attendee
			and attendee.attendee_email
			and attendee.attendee_email.strip().casefold()
			== current_attendee.attendee_email.strip().casefold()
		)
	)
	if not owns_attendee_ticket:
		frappe.throw("You are not authorized to view this ticket.")
	if registration.payment_status != "Paid":
		frappe.throw("Complete payment before viewing this ticket.")
	event_title = frappe.db.get_value(
		"Managed Event",
		registration.event,
		"event_title",
	)
	ticket_name = frappe.db.get_value(
		"Event Ticket Type",
		registration.ticket_type,
		"ticket_name",
	)

	qr_file = frappe.get_all(
		"File",
		filters={
			"file_url": registration.qr_code,
			"attached_to_doctype": registration.doctype,
			"attached_to_name": registration.name,
		},
		fields=["name"],
		limit=1,
	)

	if not qr_file:
		frappe.throw("The QR ticket image is not available.")

	file_doc = frappe.get_doc("File", qr_file[0].name)
	qr_code_data = "data:image/png;base64," + base64.b64encode(
		file_doc.get_content()
	).decode("ascii")

	return {
		"name": registration.name,
		"event": event_title,
		"attendee_name": attendee.attendee_name if attendee else "",
		"attendee_email": attendee.attendee_email if attendee else "",
		"attendee_phone": attendee.attendee_phone if attendee else "",
		"ticket_type": ticket_name,
		"ticket_price": registration.ticket_price,
		"total_amount": registration.total_amount,
		"payment_status": registration.payment_status,
		"registration_status": registration.registration_status,
		"qr_code_data": qr_code_data,
	}
