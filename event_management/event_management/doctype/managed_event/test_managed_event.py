# Copyright (c) 2026, Muskaan and Contributors
# See license.txt

import frappe
from unittest.mock import patch

from frappe.tests import IntegrationTestCase

from event_management.event_management.doctype.managed_event.managed_event import (
	_get_organizer_event_filters,
	get_organizer_checkin_report,
	get_public_event_booking_options,
)
from event_management.templates.pages.event_detail import get_context as get_event_detail_context



EXTRA_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]
IGNORE_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]



class IntegrationTestManagedevent(IntegrationTestCase):
	"""
	Integration tests for Managedevent.
	Use this class for testing interactions between multiple components.
	"""

	def test_organizer_event_filters_are_scoped_to_current_user(self):
		with patch.object(
			frappe,
			"session",
			frappe._dict(user="organizer@example.com"),
		), patch.object(frappe, "get_roles", return_value=["Event Organizer"]):
			self.assertEqual(
				_get_organizer_event_filters(),
				{"organizer": "organizer@example.com"},
			)

	def test_system_manager_event_filters_include_all_events(self):
		with patch.object(
			frappe,
			"session",
			frappe._dict(user="admin@example.com"),
		), patch.object(frappe, "get_roles", return_value=["System Manager"]):
			self.assertEqual(_get_organizer_event_filters(), {})

	def test_administrator_event_filters_include_all_events(self):
		with patch.object(
			frappe,
			"session",
			frappe._dict(user="Administrator"),
		), patch.object(frappe, "get_roles", return_value=[]):
			self.assertEqual(_get_organizer_event_filters(), {})

	def test_public_booking_options_calculate_ticket_availability(self):
		ticket = frappe._dict(
			name="TEST-TICKET",
			ticket_capacity=5,
			ticket_price=500,
		)

		with patch.object(
			frappe.db,
			"exists",
			return_value=True,
		), patch.object(
			frappe.db,
			"get_value",
			return_value=0,
		), patch.object(
			frappe,
			"get_all",
			side_effect=[[ticket], []],
		), patch.object(
			frappe.db,
			"count",
			return_value=2,
		) as count:
			options = get_public_event_booking_options("TEST-EVENT")

		self.assertEqual(options["tickets"][0].available_tickets, 3)
		self.assertEqual(
			count.call_args.kwargs["filters"]["payment_status"],
			"Paid",
		)

	def test_public_booking_options_hide_free_tickets(self):
		ticket = frappe._dict(
			name="TEST-FREE-TICKET",
			ticket_capacity=5,
			ticket_price=0,
		)

		with patch.object(
			frappe.db,
			"exists",
			return_value=True,
		), patch.object(
			frappe.db,
			"get_value",
			return_value=0,
		), patch.object(
			frappe,
			"get_all",
			side_effect=[[ticket], []],
		), patch.object(
			frappe.db,
			"count",
		) as count:
			options = get_public_event_booking_options("TEST-EVENT")

		self.assertEqual(options["tickets"], [])
		count.assert_not_called()

	def test_public_booking_options_show_unlimited_ticket_availability(self):
		ticket = frappe._dict(
			name="TEST-UNLIMITED-TICKET",
			ticket_capacity=5,
			ticket_price=500,
		)

		with patch.object(
			frappe.db,
			"exists",
			return_value=True,
		), patch.object(
			frappe.db,
			"get_value",
			return_value=1,
		), patch.object(
			frappe,
			"get_all",
			side_effect=[[ticket], []],
		), patch.object(
			frappe.db,
			"count",
		) as count:
			options = get_public_event_booking_options("TEST-EVENT")
		self.assertIsNone(options["tickets"][0].available_tickets)
		count.assert_not_called()

	def test_event_detail_context_uses_published_event_and_safe_booking_data(self):
		event = frappe._dict(
			name="TEST-EVENT",
			event_title="Test <Event>",
			description="<p>Details</p><script>alert(1)</script>",
			start_date="2026-12-24",
			start_time="11:30:00",
			end_date="2026-12-24",
			end_time="13:00:00",
			unlimited_attendees=1,
		)
		booking_options = {
			"tickets": [
				frappe._dict(
					name="TICKET-1",
					ticket_name="General",
					ticket_price=100,
					ticket_capacity=0,
					unlimited_capacity=True,
					available_tickets=None,
				)
			],
			"addons": [],
		}

		with patch.object(frappe, "form_dict", frappe._dict(event_name="TEST-EVENT")), patch(
			"event_management.templates.pages.event_detail.get_published_event",
			return_value=event,
		), patch(
			"event_management.templates.pages.event_detail.get_public_event_booking_options",
			return_value=booking_options,
		):
			context = get_event_detail_context(frappe._dict())

		self.assertEqual(context.event.name, "TEST-EVENT")
		self.assertNotIn("<script>", context.event.description)
		self.assertEqual(context.tickets, booking_options["tickets"])
		self.assertEqual(context.booking_url, "/event_management/book-ticket/TEST-EVENT")
		self.assertFalse(context.is_sold_out)
		self.assertEqual(context.no_cache, 1)
		html = frappe.render_template("templates/pages/event_detail.html", context)
		self.assertIn("Test &lt;Event&gt;", html)
		self.assertNotIn("<script>", html)

	def test_event_detail_context_hides_unpublished_events(self):
		with patch.object(frappe, "form_dict", frappe._dict(event_name="DRAFT-EVENT")), patch(
			"event_management.templates.pages.event_detail.get_published_event",
			return_value=None,
		):
			context = get_event_detail_context(frappe._dict())

		self.assertIsNone(context.event)
		self.assertEqual(context.http_status_code, 404)
		self.assertNotIn("tickets", context)

	def test_checkin_report_is_filtered_by_event_day_and_includes_gate(self):
		event = frappe._dict(name="TEST-MULTI-DAY-EVENT", event_title="Three-day event")
		registrations = [
			frappe._dict(
				name="REG-DAY-1",
				event=event.name,
				attendee="ATTENDEE-1",
				registration_status="Checked In",
				payment_status="Paid",
				checkin_time="2026-12-23 09:00:00",
			),
			frappe._dict(
				name="REG-DAY-2",
				event=event.name,
				attendee="ATTENDEE-2",
				registration_status="Confirmed",
				payment_status="Paid",
				checkin_time=None,
			),
		]

		def get_all(doctype, filters=None, **kwargs):
			if doctype == "Managed Event":
				return [event]
			if doctype == "Event Registration":
				return [frappe._dict(registration.copy()) for registration in registrations]
			if doctype == "Event Check-in":
				if frappe.utils.getdate(filters["checkin_date"]) == frappe.utils.getdate("2026-12-23"):
					return [
						frappe._dict(
							registration="REG-DAY-1",
							checkin_time="2026-12-23 09:00:00",
							gate="Gate A",
						)
					]
				return []
			if doctype == "Event Attendee":
				return [
					frappe._dict(
						name="ATTENDEE-1",
						attendee_name="Attendee One",
						attendee_email="one@example.com",
						attendee_phone=None,
					),
					frappe._dict(
						name="ATTENDEE-2",
						attendee_name="Attendee Two",
						attendee_email="two@example.com",
						attendee_phone=None,
					),
				]
			self.fail(f"Unexpected lookup: {doctype}")

		with patch.object(
			frappe,
			"session",
			frappe._dict(user="Administrator"),
		), patch.object(frappe, "get_all", side_effect=get_all):
			day_one = get_organizer_checkin_report(
				event=event.name,
				checkin_date="2026-12-23",
			)
			day_two = get_organizer_checkin_report(
				event=event.name,
				checkin_date="2026-12-24",
			)

		self.assertEqual(day_one["checked_in"], 1)
		self.assertTrue(day_one["attendees"][0].checked_in_for_date)
		self.assertEqual(day_one["attendees"][0].checkin_gate, "Gate A")
		self.assertEqual(day_two["checked_in"], 0)
		self.assertFalse(day_two["attendees"][0].checked_in_for_date)
