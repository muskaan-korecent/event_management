# Copyright (c) 2026, Muskaan and Contributors
# See license.txt

import frappe
from unittest.mock import patch

from frappe.tests import IntegrationTestCase

from event_management.event_management.doctype.managed_event.managed_event import (
	_get_organizer_event_filters,
	get_public_event_booking_options,
)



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
