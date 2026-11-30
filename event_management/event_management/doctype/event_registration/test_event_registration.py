
# Copyright (c) 2026, Muskaan and Contributors
# See license.txt

from unittest.mock import Mock, patch

import frappe
from frappe.tests import IntegrationTestCase

from event_management.event_management.doctype.event_attendee import api as attendee_api
from event_management.event_management.doctype.event_attendee.api import (
    _get_or_create_current_user_attendee,
    get_current_user_attendee,
    get_session_user,
)
from event_management.event_management.doctype.event_registration import api as registration_api
from event_management.event_management.doctype.event_registration import (
    event_registration as registration_document,
)
from event_management.event_management.doctype.event_registration.event_registration import (
    check_in_with_qr,
    cancel_my_registration,
    create_signed_qr_token,
    get_my_registrations,
    verify_signed_qr_token,
)
from event_management.event_management.doctype.event_registration.api import (
    create_ticket_group,
    get_ticket_group_details,
    get_ticket_details,
    mark_ticket_group_paid,
    register_for_event,
)


class IntegrationTestEventRegistration(IntegrationTestCase):

    def test_guest_cannot_resolve_attendee_from_email(self):
        with patch.object(frappe, "session", frappe._dict(user="Guest")), patch.object(
            frappe,
            "get_doc",
        ) as get_doc:
            with self.assertRaises(frappe.ValidationError):
                _get_or_create_current_user_attendee()

        get_doc.assert_not_called()

    def test_guest_can_check_session_login_state(self):
        with patch.object(frappe, "session", frappe._dict(user="Guest")):
            self.assertEqual(get_session_user(), "Guest")

    def test_current_frappe_user_updates_matching_attendee_profile(self):
        attendee = Mock(
            name="TEST-ATTENDEE",
            attendee_name="Sandeep",
            attendee_email="muskaan@example.com",
            attendee_phone="",
        )
        user = frappe._dict(
            email="muskaan@example.com",
            full_name="Muskaan",
            mobile_no="1234567890",
        )
        with patch.object(frappe, "session", frappe._dict(user="muskaan@example.com")), patch.object(
            frappe,
            "get_doc",
            side_effect=[user, attendee],
        ), patch.object(
            frappe,
            "get_list",
            return_value=[frappe._dict(name="TEST-ATTENDEE")],
        ):
            result = _get_or_create_current_user_attendee()

        self.assertEqual(result, attendee)
        self.assertEqual(attendee.attendee_name, "Muskaan")
        self.assertEqual(attendee.attendee_phone, "1234567890")
        attendee.save.assert_called_once_with()

    def test_register_for_event_submits_registration(self):
        registration = Mock()
        registration.name = "TEST-SUBMITTED-REGISTRATION"
        registration.qr_code_token = "test-qr-token"
        registration.qr_code = "/files/test-qr.png"

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="TEST-PURCHASER",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe.db,
            "exists",
            return_value="TEST-ATTENDEE",
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration,
        ):
            result = register_for_event(
                "TEST-ATTENDEE",
                "TEST-EVENT",
                "TEST-TICKET",
            )

        registration.insert.assert_called_once_with(ignore_permissions=True)
        registration.submit.assert_called_once_with()
        self.assertEqual(result["name"], "TEST-SUBMITTED-REGISTRATION")

    def test_register_for_someone_else_creates_attendee_and_registration(self):
        attendee = Mock()
        attendee.name = "TEST-OTHER-ATTENDEE"
        registration = Mock()
        registration.name = "TEST-OTHER-REGISTRATION"
        registration.qr_code_token = "test-qr-token"
        registration.qr_code = "/files/test-qr.png"

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="TEST-PURCHASER",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_all",
            return_value=[],
        ), patch.object(
            frappe.db,
            "exists",
            return_value="TEST-OTHER-ATTENDEE",
        ), patch.object(
            frappe,
            "get_doc",
            side_effect=[attendee, registration],
        ):
            result = register_for_event(
                event="TEST-EVENT",
                ticket_type="TEST-TICKET",
                attendee_details={
                    "attendee_name": "Other Attendee",
                    "attendee_email": "other@example.com",
                    "attendee_phone": "1234567890",
                },
            )

        attendee.insert.assert_called_once_with(ignore_permissions=True)
        registration.insert.assert_called_once_with(ignore_permissions=True)
        registration.submit.assert_called_once_with()
        self.assertEqual(result["name"], "TEST-OTHER-REGISTRATION")

    def test_group_booking_rejects_insufficient_capacity_before_creating_tickets(self):
        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(name="TEST-PURCHASER"),
        ), patch.object(
            frappe.db,
            "exists",
            return_value=True,
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                frappe._dict(
                    event_status="Published",
                    registration_deadline=None,
                ),
                frappe._dict(
                    event="TEST-EVENT",
                    ticket_capacity=3,
                    ticket_price=500,
                ),
            ],
        ), patch.object(
            frappe.db,
            "count",
            return_value=2,
        ), patch.object(
            frappe,
            "get_doc",
        ) as get_doc:
            with self.assertRaises(frappe.ValidationError):
                create_ticket_group(
                    event="TEST-EVENT",
                    ticket_type="TEST-TICKET",
                    attendees=[
                        {
                            "attendee_name": "Attendee One",
                            "attendee_email": "one@example.com",
                        },
                        {
                            "attendee_name": "Attendee Two",
                            "attendee_email": "two@example.com",
                        },
                    ],
                )

        get_doc.assert_not_called()

    def test_single_ticket_booking_confirms_registration_without_payment(self):
        attendee_doc = Mock()
        attendee_doc.name = "TEST-ATTENDEE"
        registration = Mock(total_amount=500)

        def get_value(doctype, name, fieldname, **kwargs):
            if doctype == "Managed event":
                return frappe._dict(
                    event_status="Published",
                    registration_deadline=None,
                )
            if doctype == "Event Ticket Type":
                return frappe._dict(
                    event="TEST-EVENT",
                    ticket_capacity=5,
                    ticket_price=500,
                )
            if doctype == "Event Attendee":
                return "buyer@example.com"
            self.fail(f"Unexpected lookup: {doctype}")

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(name="TEST-PURCHASER"),
        ), patch.object(
            frappe.db,
            "exists",
            return_value=True,
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=get_value,
        ), patch.object(
            frappe.db,
            "sql",
            return_value=[],
        ), patch.object(
            frappe.db,
            "count",
            return_value=0,
        ), patch.object(
            frappe,
            "get_doc",
            side_effect=[attendee_doc, registration],
        ) as get_doc:
            create_ticket_group(
                event="TEST-EVENT",
                ticket_type="TEST-TICKET",
                attendees=[
                    {
                        "attendee_name": "Attendee One",
                        "attendee_email": "one@example.com",
                    },
                ],
            )

        registration_data = get_doc.call_args_list[1].args[0]
        self.assertEqual(registration_data["registration_status"], "Confirmed")
        self.assertEqual(registration_data["payment_status"], "Pending")
        registration.insert.assert_called_once_with(ignore_permissions=True)
        registration.submit.assert_called_once_with()

    def test_group_booking_creates_confirmed_registration_per_attendee(self):
        attendee_docs = [
            Mock(name="TEST-ATTENDEE-ONE"),
            Mock(name="TEST-ATTENDEE-TWO"),
        ]
        attendee_docs[0].name = "TEST-ATTENDEE-ONE"
        attendee_docs[1].name = "TEST-ATTENDEE-TWO"
        registrations = [Mock(total_amount=500), Mock(total_amount=500)]
        get_doc_results = [
            attendee_docs[0],
            registrations[0],
            attendee_docs[1],
            registrations[1],
        ]

        def get_value(doctype, name, fieldname, **kwargs):
            if doctype == "Managed event":
                return frappe._dict(
                    event_status="Published",
                    registration_deadline=None,
                )
            if doctype == "Event Ticket Type":
                return frappe._dict(
                    event="TEST-EVENT",
                    ticket_capacity=5,
                    ticket_price=500,
                )
            if doctype == "Event Attendee":
                return "buyer@example.com"
            self.fail(f"Unexpected lookup: {doctype}")

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(name="TEST-PURCHASER"),
        ), patch.object(
            frappe.db,
            "exists",
            return_value=True,
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=get_value,
        ), patch.object(
            frappe.db,
            "sql",
            return_value=[],
        ), patch.object(
            frappe.db,
            "count",
            return_value=0,
        ), patch.object(
            frappe,
            "get_doc",
            side_effect=get_doc_results,
        ) as get_doc:
            result = create_ticket_group(
                event="TEST-EVENT",
                ticket_type="TEST-TICKET",
                attendees=[
                    {
                        "attendee_name": "Attendee One",
                        "attendee_email": "one@example.com",
                    },
                    {
                        "attendee_name": "Attendee Two",
                        "attendee_email": "two@example.com",
                    },
                ],
            )

        self.assertEqual(result["total_tickets"], 2)
        self.assertEqual(result["total_amount"], 1000)
        self.assertTrue(result["booking_reference"])
        self.assertEqual(get_doc.call_count, 4)
        for registration in registrations:
            registration.insert.assert_called_once_with(ignore_permissions=True)
            registration.submit.assert_called_once_with()
        registration_docs = [
            call.args[0]
            for call in get_doc.call_args_list
            if call.args[0].get("doctype") == "Event Registration"
        ]
        self.assertEqual(len(registration_docs), 2)
        self.assertEqual(
            {doc["booking_reference"] for doc in registration_docs},
            {result["booking_reference"]},
        )
        self.assertEqual(
            {doc["booking_person"] for doc in registration_docs},
            {"TEST-PURCHASER"},
        )
        self.assertEqual(
            {doc["booking_email"] for doc in registration_docs},
            {"buyer@example.com"},
        )
        self.assertTrue(
            all(doc["registration_status"] == "Confirmed" for doc in registration_docs)
        )

    def test_only_event_organizers_can_mark_group_paid(self):
        with patch.object(
            frappe,
            "get_roles",
            return_value=["System Manager"],
        ), patch.object(
            frappe,
            "get_all",
            return_value=[
                frappe._dict(name="REG-1", event="TEST-EVENT", registration_status="Pending"),
                frappe._dict(name="REG-2", event="TEST-EVENT", registration_status="Pending"),
            ],
        ), patch.object(
            frappe,
            "get_doc",
        ) as get_doc:
            first = Mock()
            second = Mock()
            first.registration_status = "Pending"
            second.registration_status = "Pending"
            get_doc.side_effect = [first, second]
            result = mark_ticket_group_paid("test-reference")

        self.assertTrue(result["success"])
        self.assertEqual(first.payment_status, "Paid")
        self.assertEqual(first.registration_status, "Confirmed")
        self.assertEqual(second.payment_status, "Paid")
        self.assertEqual(second.registration_status, "Confirmed")
        first.save.assert_called_once_with(ignore_permissions=True)
        second.save.assert_called_once_with(ignore_permissions=True)

    def test_group_details_confirm_pending_tickets_and_expose_qrs(self):
        registration_rows = [
            frappe._dict(
                name="REG-PAID",
                attendee="ATTENDEE-ONE",
                booking_person="BOOKER",
                booking_email="buyer@example.com",
                event="TEST-EVENT",
                ticket_type="TEST-TICKET",
                registration_status="Confirmed",
                payment_status="Paid",
                ticket_price=500,
                total_amount=500,
                qr_code="/files/paid.png",
                qr_code_token="paid-qr-token",
            ),
            frappe._dict(
                name="REG-PENDING",
                attendee="ATTENDEE-TWO",
                booking_person="BOOKER",
                booking_email="buyer@example.com",
                event="TEST-EVENT",
                ticket_type="TEST-TICKET",
                registration_status="Pending",
                payment_status="Pending",
                ticket_price=500,
                total_amount=500,
                qr_code=None,
                qr_code_token=None,
            ),
        ]
        registration_doc = Mock(
            registration_status="Confirmed",
            payment_status="Pending",
            qr_code="/files/pending.png",
            qr_code_token="pending-qr-token",
        )
        reference = "TEST-GROUP"

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BOOKER",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_all",
            return_value=registration_rows,
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration_doc,
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                frappe._dict(attendee_name="One", attendee_email="one@example.com"),
                "Regular",
                frappe._dict(attendee_name="Two", attendee_email="two@example.com"),
                "Regular",
                "Test Event",
                "Regular",
            ],
        ):
            result = get_ticket_group_details(reference)

        self.assertEqual(result["payment_status"], "Pending")
        self.assertEqual(
            [ticket["registration_status"] for ticket in result["tickets"]],
            ["Confirmed", "Confirmed"],
        )
        self.assertEqual(
            [ticket["has_qr_code"] for ticket in result["tickets"]],
            [True, True],
        )

    def test_group_details_reject_another_users_booking(self):
        registration = frappe._dict(
            name="OTHER-REGISTRATION",
            booking_person="OTHER-ATTENDEE",
            booking_email="other@example.com",
            registration_status="Confirmed",
        )
        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BUYER-ATTENDEE",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_all",
            return_value=[registration],
        ):
            with self.assertRaises(frappe.ValidationError):
                get_ticket_group_details("OTHER-BOOKING")

    def test_paid_group_repairs_missing_qr_tokens_and_images(self):
        registration_rows = [
            frappe._dict(
                name="REG-PAID-ONE",
                attendee="ATTENDEE-ONE",
                booking_person="BOOKER",
                booking_email="buyer@example.com",
                event="TEST-EVENT",
                ticket_type="TEST-TICKET",
                registration_status="Confirmed",
                payment_status="Paid",
                ticket_price=500,
                total_amount=500,
                qr_code=None,
                qr_code_token=None,
            ),
            frappe._dict(
                name="REG-PAID-TWO",
                attendee="ATTENDEE-TWO",
                booking_person="BOOKER",
                booking_email="buyer@example.com",
                event="TEST-EVENT",
                ticket_type="TEST-TICKET",
                registration_status="Confirmed",
                payment_status="Paid",
                ticket_price=500,
                total_amount=500,
                qr_code=None,
                qr_code_token=None,
            ),
        ]
        registration_docs = [
            Mock(qr_code_token="generated-qr-one", qr_code="/files/one.png"),
            Mock(qr_code_token="generated-qr-two", qr_code="/files/two.png"),
        ]
        reference = "TEST-PAID-GROUP"

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BOOKER",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_all",
            return_value=registration_rows,
        ), patch.object(
            frappe,
            "get_doc",
            side_effect=registration_docs,
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                frappe._dict(attendee_name="One", attendee_email="one@example.com"),
                "Regular",
                frappe._dict(attendee_name="Two", attendee_email="two@example.com"),
                "Regular",
                "Test Event",
                "Regular",
            ],
        ):
            result = get_ticket_group_details(reference)

        self.assertEqual(
            [ticket["has_qr_code"] for ticket in result["tickets"]],
            [True, True],
        )
        for registration in registration_docs:
            registration.generate_qr_token.assert_called_once_with()
            registration.generate_qr_image.assert_called_once_with()
            registration.db_set.assert_called_once_with(
                "qr_code_token",
                registration.qr_code_token,
                update_modified=False,
            )

    def test_single_pending_payment_registration_can_show_its_qr(self):
        registration = frappe._dict(
            name="REG-SINGLE",
            attendee="ATTENDEE-ONE",
            booking_person="BOOKER",
            booking_email="buyer@example.com",
            event="TEST-EVENT",
            ticket_type="TEST-TICKET",
            registration_status="Confirmed",
            payment_status="Pending",
            ticket_price=500,
            total_amount=500,
            qr_code="/files/single-ticket.png",
            qr_code_token="single-ticket-qr",
        )
        reference = "TEST-SINGLE-GROUP"

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BOOKER",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_all",
            return_value=[registration],
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                frappe._dict(attendee_name="One", attendee_email="one@example.com"),
                "Regular",
                "Test Event",
                "Regular",
            ],
        ):
            result = get_ticket_group_details(reference)

        self.assertEqual(result["payment_status"], "Pending")
        self.assertEqual(
            result["tickets"][0]["has_qr_code"],
            True,
        )

    def test_existing_single_pending_ticket_is_confirmed_and_gets_a_qr(self):
        registration_row = frappe._dict(
            name="REG-LEGACY-SINGLE",
            attendee="ATTENDEE-ONE",
            booking_person="BOOKER",
            booking_email="buyer@example.com",
            event="TEST-EVENT",
            ticket_type="TEST-TICKET",
            registration_status="Pending",
            payment_status="Pending",
            ticket_price=500,
            total_amount=500,
            qr_code_token=None,
        )
        registration_doc = Mock(
            registration_status="Confirmed",
            payment_status="Pending",
            qr_code_token="generated-single-qr",
        )
        reference = "TEST-LEGACY-SINGLE"

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BOOKER",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_all",
            return_value=[registration_row],
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration_doc,
        ) as get_doc, patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                frappe._dict(attendee_name="One", attendee_email="one@example.com"),
                "Regular",
                "Test Event",
                "Regular",
            ],
        ):
            result = get_ticket_group_details(reference)

        get_doc.assert_called_once_with("Event Registration", "REG-LEGACY-SINGLE")
        registration_doc.save.assert_called_once_with(ignore_permissions=True)
        self.assertEqual(registration_doc.registration_status, "Confirmed")
        self.assertEqual(
            result["tickets"][0]["has_qr_code"],
            True,
        )

    def test_booking_owner_can_view_friend_ticket_without_qr_token(self):
        registration = frappe._dict(
            name="FRIEND-REGISTRATION",
            booking_person="BUYER-ATTENDEE",
            booking_email="buyer@example.com",
            attendee="FRIEND-ATTENDEE",
            event="TEST-EVENT",
            ticket_type="TEST-TICKET",
            ticket_price=500,
            total_amount=500,
            payment_status="Pending",
            registration_status="Confirmed",
            qr_code="/private/files/ticket.png",
            doctype="Event Registration",
        )
        attendee = frappe._dict(
            attendee_name="Friend",
            attendee_email="friend@example.com",
            attendee_phone="",
        )
        file_doc = Mock()
        file_doc.get_content.return_value = b"png"

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BUYER-ATTENDEE",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_doc",
            side_effect=[registration, file_doc],
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[attendee, "DevCon", "Regular"],
        ), patch.object(
            frappe,
            "get_all",
            return_value=[frappe._dict(name="TICKET-FILE")],
        ):
            result = get_ticket_details(registration.name)

        self.assertEqual(result["attendee_name"], "Friend")
        self.assertTrue(result["qr_code_data"].startswith("data:image/png;base64,"))

    def test_user_cannot_view_another_users_ticket(self):
        registration = frappe._dict(
            name="OTHER-REGISTRATION",
            booking_person="OTHER-ATTENDEE",
            booking_email="other@example.com",
            attendee="FRIEND-ATTENDEE",
        )
        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BUYER-ATTENDEE",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration,
        ), patch.object(
            frappe.db,
            "get_value",
            return_value=frappe._dict(attendee_email="friend@example.com"),
        ):
            with self.assertRaises(frappe.ValidationError):
                get_ticket_details(registration.name)

    def test_qr_token_generated_for_paid_confirmed_registration(self):
        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "payment_status": "Paid",
            "registration_status": "Confirmed"
        })

        registration.generate_qr_token()

        self.assertTrue(registration.qr_code_token)
        self.assertTrue(verify_signed_qr_token(registration.qr_code_token))

    def test_qr_token_generated_for_pending_registration(self):
        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "payment_status": "Pending",
            "registration_status": "Pending"
        })

        registration.generate_qr_token()

        self.assertTrue(registration.qr_code_token)
        self.assertTrue(verify_signed_qr_token(registration.qr_code_token))

    def test_qr_token_generated_for_cancelled_registration(self):
        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "payment_status": "Refunded",
            "registration_status": "Cancelled"
        })

        registration.generate_qr_token()

        self.assertTrue(registration.qr_code_token)
        self.assertTrue(verify_signed_qr_token(registration.qr_code_token))

    def test_qr_token_generated_for_confirmed_pending_payment_registration(self):
        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "payment_status": "Pending",
            "registration_status": "Confirmed"
        })

        registration.generate_qr_token()

        self.assertTrue(registration.qr_code_token)
        self.assertTrue(verify_signed_qr_token(registration.qr_code_token))

    def test_existing_qr_token_is_not_changed(self):
        existing_token = create_signed_qr_token()

        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "payment_status": "Paid",
            "registration_status": "Confirmed",
            "qr_code_token": existing_token
        })

        registration.generate_qr_token()

        self.assertEqual(
            registration.qr_code_token,
            existing_token
        )

    def test_invalid_qr_token_signature_is_rejected(self):
        token = create_signed_qr_token()
        tampered_token = token[:-1] + (
            "0" if token[-1] != "0" else "1"
        )

        self.assertFalse(verify_signed_qr_token(tampered_token))

    def test_ticket_capacity_prevents_overselling(self):
        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "name": "TEST-REGISTRATION-2",
            "ticket_type": "TEST-TICKET",
            "registration_status": "Pending"
        })

        with patch.object(
            frappe.db,
            "get_value",
            return_value=1
        ), patch.object(
            frappe.db,
            "count",
            return_value=1
        ):
            with self.assertRaises(frappe.ValidationError):
                registration.check_ticket_capacity()

    def test_addon_stock_prevents_overselling(self):
        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "name": "TEST-ADDON-REGISTRATION",
            "addons": [
                {
                    "addon": "TEST-ADDON",
                    "quantity": 2
                }
            ]
        })

        mock_stock_rows = [
            frappe._dict(parent="REG-1", quantity=3),
            frappe._dict(parent="REG-2", quantity=1),
        ]

        with patch.object(
            frappe.db, "get_value", side_effect=[5, "Confirmed", "Confirmed"]
        ), patch.object(
            frappe, "get_all", return_value=mock_stock_rows
        ):
            with self.assertRaises(frappe.ValidationError):
                registration.check_addon_stock()

    def test_non_gate_staff_cannot_check_in(self):
        with patch.object(
            frappe,
            "get_roles",
            return_value=["System Manager"]
        ):
            with self.assertRaises(frappe.ValidationError):
                check_in_with_qr("test_qr_token")

    def test_duplicate_qr_scan_is_rejected(self):
        valid_token = create_signed_qr_token()

        registration = frappe._dict({
            "name": "TEST-REG-001",
            "attendee": "TEST-ATTENDEE",
            "event": "TEST-EVENT",
            "ticket_type": "TEST-TICKET",
            "payment_status": "Paid",
            "registration_status": "Checked In",
            "checkin_time": "2026-11-24 10:00:00"
        })

        with patch.object(
            frappe,
            "get_roles",
            return_value=["Gate Staff"]
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                "TEST-REG-001",
                frappe._dict(
                    attendee_name="Test Attendee",
                    attendee_email="test@example.com"
                )
            ]
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration
        ):
            result = check_in_with_qr(valid_token)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["message"],
            "This attendee has already been checked in."
        )

    def test_confirmed_pending_payment_registration_can_check_in(self):
        valid_token = create_signed_qr_token()
        registration = frappe._dict({
            "name": "TEST-REG-PENDING-PAYMENT",
            "attendee": "TEST-ATTENDEE",
            "event": "TEST-EVENT",
            "ticket_type": "TEST-TICKET",
            "payment_status": "Pending",
            "registration_status": "Confirmed"
        })

        with patch.object(
            frappe,
            "get_roles",
            return_value=["Gate Staff"]
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                registration.name,
                frappe._dict(
                    attendee_name="Test Attendee",
                    attendee_email="test@example.com"
                )
            ]
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration
        ), patch.object(
            frappe.db,
            "set_value"
        ):
            result = check_in_with_qr(valid_token)

        self.assertTrue(result["success"])
        self.assertEqual(result["payment_status"], "Pending")
        self.assertEqual(result["registration_status"], "Checked In")

    def test_my_bookings_include_every_attendee_in_authenticated_booking(self):
        registration_rows = [
            frappe._dict(
                name="BUYER-REGISTRATION",
                booking_reference="BOOKING-1",
                booking_email="buyer@example.com",
                attendee_email="buyer@example.com",
                qr_code_token="buyer-qr",
            ),
            frappe._dict(
                name="FRIEND-REGISTRATION",
                booking_reference="BOOKING-1",
                booking_email="buyer@example.com",
                attendee_email="friend@example.com",
                qr_code_token="friend-qr",
            ),
        ]

        with patch.object(
            registration_document,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BUYER-ATTENDEE",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe.db,
            "sql",
            return_value=[frappe._dict(name="BUYER-ATTENDEE")],
        ), patch.object(
            frappe,
            "get_all",
            return_value=registration_rows,
        ) as get_all, patch(
            "event_management.event_management.doctype.event_registration.event_registration.add_attendee_details",
            return_value=registration_rows,
        ):
            result = get_my_registrations()

        self.assertEqual(
            [row.name for row in result],
            ["BUYER-REGISTRATION", "FRIEND-REGISTRATION"],
        )
        self.assertTrue(all(row.has_qr_code for row in result))
        self.assertTrue(
            all("qr_code_token" not in row for row in result)
        )
        self.assertIn(
            {"booking_email": "buyer@example.com"},
            get_all.call_args.kwargs["or_filters"],
        )

    def test_current_user_attendee_profile_has_no_browser_access_token(self):
        attendee = frappe._dict(
            name="AUTHENTICATED-ATTENDEE",
            attendee_name="Muskaan",
            attendee_email="user@example.com",
            attendee_phone="1234567890",
        )
        with patch.object(
            attendee_api,
            "_get_or_create_current_user_attendee",
            return_value=attendee,
        ):
            result = get_current_user_attendee()

        self.assertEqual(
            result,
            {
                "name": "AUTHENTICATED-ATTENDEE",
                "attendee_name": "Muskaan",
                "attendee_email": "user@example.com",
                "attendee_phone": "1234567890",
            },
        )

    def test_booking_owner_can_cancel_friend_ticket(self):
        registration = frappe._dict(
            name="TEST-CANCEL-REGISTRATION",
            attendee="FRIEND-ATTENDEE",
            booking_person="BUYER-ATTENDEE",
            booking_email="buyer@example.com",
            event="TEST-EVENT",
            registration_status="Confirmed",
        )
        event = frappe._dict(
            start_date="2027-01-01",
            start_time="10:00:00",
        )

        with patch.object(
            registration_document,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BUYER-ATTENDEE",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration,
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=["friend@example.com", event],
        ), patch.object(
            frappe.db,
            "set_value",
        ) as set_value:
            result = cancel_my_registration(registration.name)

        self.assertTrue(result["success"])
        set_value.assert_called_once()

    def test_other_user_cannot_cancel_booking(self):
        registration = frappe._dict(
            name="TEST-OTHER-REGISTRATION",
            attendee="OTHER-ATTENDEE",
            booking_person="OTHER-BOOKER",
            booking_email="other@example.com",
            event="TEST-EVENT",
            registration_status="Confirmed",
        )

        with patch.object(
            registration_document,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BUYER-ATTENDEE",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration,
        ), patch.object(
            frappe.db,
            "get_value",
            return_value="friend@example.com",
        ):
            with self.assertRaises(frappe.ValidationError):
                cancel_my_registration(registration.name)

    def test_authenticated_attendee_can_cancel_legacy_registration(self):
        registration = frappe._dict(
            name="TEST-LEGACY-REGISTRATION",
            attendee="BUYER-ATTENDEE",
            booking_person=None,
            booking_email=None,
            event="TEST-EVENT",
            registration_status="Confirmed",
        )
        event = frappe._dict(
            start_date="2027-01-01",
            start_time="10:00:00",
        )

        with patch.object(
            registration_document,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="BUYER-ATTENDEE",
                attendee_email="buyer@example.com",
            ),
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration,
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=["buyer@example.com", event],
        ), patch.object(
            frappe.db,
            "set_value",
        ) as set_value:
            result = cancel_my_registration(registration.name)

        self.assertTrue(result["success"])
        set_value.assert_called_once()

    def test_invalid_qr_token_is_rejected(self):
        with patch.object(
            frappe,
            "get_roles",
            return_value=["Gate Staff"]
        ):
            with self.assertRaises(frappe.ValidationError):
                check_in_with_qr("invalid_qr_token")
