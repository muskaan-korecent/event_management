import frappe
from frappe.rate_limiter import rate_limit


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def get_session_user():
	return frappe.session.user


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def get_session_context():
	csrf_token = frappe.sessions.get_csrf_token()
	frappe.db.commit()
	return {
		"user": frappe.session.user,
		"csrf_token": csrf_token,
	}


def _get_or_create_current_user_attendee():
	if frappe.session.user == "Guest":
		frappe.throw("Log in with your Frappe account to book tickets.")

	user = frappe.get_doc("User", frappe.session.user)
	email = (user.email or "").strip() if user else ""
	if not email:
		frappe.throw("Your Frappe account must have an email address to book tickets.")

	existing_name = frappe.db.get_value(
		"Event Attendee",
		{"attendee_email": email},
		"name",
		order_by="creation asc",
	)
	if existing_name:
		attendee = frappe.get_doc("Event Attendee", existing_name)
		changed = False
		name = (user.full_name or "").strip()
		phone = (user.mobile_no or "").strip()
		if name and attendee.attendee_name != name:
			attendee.attendee_name = name
			changed = True
		if phone and attendee.attendee_phone != phone:
			attendee.attendee_phone = phone
			changed = True
		if attendee.attendee_email != email:
			attendee.attendee_email = email
			changed = True
		if changed:
			attendee.save(ignore_permissions=True)
		return attendee

	attendee = frappe.get_doc(
		{
			"doctype": "Event Attendee",
			"attendee_name": (user.full_name or email).strip(),
			"attendee_email": email,
			"attendee_phone": (user.mobile_no or "").strip(),
		}
	)
	attendee.insert(ignore_permissions=True)
	return attendee


@frappe.whitelist()
def get_current_user_attendee():
	attendee = _get_or_create_current_user_attendee()
	return {
		"name": attendee.name,
		"attendee_name": attendee.attendee_name,
		"attendee_email": attendee.attendee_email,
		"attendee_phone": attendee.attendee_phone or "",
	}
