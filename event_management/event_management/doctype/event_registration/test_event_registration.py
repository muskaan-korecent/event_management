
# Copyright (c) 2026, Muskaan and Contributors
# See license.txt

import hashlib
import hmac
from datetime import datetime
from unittest.mock import Mock, patch

import frappe
from frappe.tests import IntegrationTestCase

from event_management.event_management.doctype.event_attendee import api as attendee_api
from event_management.event_management.doctype.event_attendee.api import (
    _get_or_create_current_user_attendee,
    get_current_user_attendee,
    get_session_context,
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
    get_qr_signing_key,
    get_my_registrations,
    verify_signed_qr_token,
)
from event_management.event_management.doctype.event_registration.api import (
    create_ticket_payment_order,
    create_ticket_group,
    get_ticket_group_details,
    get_ticket_details,
    mark_ticket_group_paid,
    register_for_event,
    verify_ticket_payment,
)


class IntegrationTestEventRegistration(IntegrationTestCase):

    def test_qr_signing_key_uses_frappe_encryption_key(self):
        with patch.object(
            registration_document,
            "get_encryption_key",
            return_value="frappe-encryption-key",
        ) as get_encryption_key:
            self.assertEqual(
                get_qr_signing_key(),
                b"frappe-encryption-key",
            )

        get_encryption_key.assert_called_once_with()

    def test_qr_image_generation_creates_png(self):
        registration = frappe.get_doc(
            {
                "doctype": "Event Registration",
                "name": "TEST-QR-IMAGE",
                "qr_code_token": create_signed_qr_token(),
            }
        )
        file_doc = frappe._dict(file_url="/private/files/test.png")
        with patch.object(
            registration_document,
            "save_file",
            return_value=file_doc,
        ) as save_file, patch.object(registration, "db_set"):
            registration.generate_qr_image()

        self.assertEqual(
            save_file.call_args.kwargs["content"][:8],
            b"\x89PNG\r\n\x1a\n",
        )
        self.assertEqual(registration.qr_code, file_doc.file_url)

    def test_guest_cannot_resolve_attendee_from_email(self):
        with patch.object(frappe, "session", frappe._dict(user="Guest")), patch.object(
            frappe,
            "get_doc",
        ) as get_doc:
            with self.assertRaises(frappe.ValidationError):
                _get_or_create_current_user_attendee()

        get_doc.assert_not_called()

    def test_guest_can_check_session_login_state(self):
        with patch.object(frappe, "session", frappe._dict(user="Guest")), patch.object(
            frappe.sessions,
            "get_csrf_token",
            return_value="test-csrf-token",
        ), patch.object(frappe.db, "commit") as commit:
            self.assertEqual(
                get_session_context(),
                {"user": "Guest", "csrf_token": "test-csrf-token"},
            )
            commit.assert_called_once_with()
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
            frappe.db,
            "get_value",
            return_value="TEST-ATTENDEE",
        ):
            result = _get_or_create_current_user_attendee()

        self.assertEqual(result, attendee)
        self.assertEqual(attendee.attendee_name, "Muskaan")
        self.assertEqual(attendee.attendee_phone, "1234567890")
        attendee.save.assert_called_once_with(ignore_permissions=True)

    def test_current_frappe_user_creates_attendee_without_doctype_permissions(self):
        user = frappe._dict(
            email="muskaan@example.com",
            full_name="Muskaan",
            mobile_no="1234567890",
        )
        attendee = Mock()
        with patch.object(frappe, "session", frappe._dict(user="muskaan@example.com")), patch.object(
            frappe,
            "get_doc",
            side_effect=[user, attendee],
        ), patch.object(
            frappe.db,
            "get_value",
            return_value=None,
        ):
            result = _get_or_create_current_user_attendee()

        self.assertEqual(result, attendee)
        attendee.insert.assert_called_once_with(ignore_permissions=True)

    def test_booking_defers_email_notifications_until_payment(self):
        registration = Mock()
        registration.flags = frappe._dict()
        notification = frappe._dict(name="Ticket Email")

        with patch.object(
            frappe,
            "get_all",
            return_value=[notification],
        ):
            registration_api._defer_registration_email_notifications(registration)

        self.assertEqual(
            registration.flags.notifications_executed,
            ["Ticket Email"],
        )

    def test_paid_registration_queues_email_once(self):
        registration = Mock(ticket_email_sent=0)
        alert = frappe._dict(name="Ticket Email")
        notification = Mock()

        with patch.object(frappe, "get_all", return_value=[alert]), patch.object(
            frappe,
            "get_doc",
            return_value=notification,
        ), patch.object(
            registration,
            "db_set",
            side_effect=lambda field, value, **kwargs: setattr(registration, field, value),
        ) as db_set:
            registration_api._queue_paid_registration_emails(registration)
            registration_api._queue_paid_registration_emails(registration)

        notification.queue_send.assert_called_once_with(registration)
        db_set.assert_called_once_with(
            "ticket_email_sent",
            1,
            update_modified=False,
        )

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

    def test_single_ticket_booking_does_not_consume_inventory_before_payment(self):
        attendee_doc = Mock()
        attendee_doc.name = "TEST-ATTENDEE"
        registration = Mock(name="REG-SINGLE", total_amount=500)

        def get_value(doctype, name, fieldname, **kwargs):
            if doctype == "Managed Event":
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
            frappe,
            "get_all",
            return_value=[],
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
        self.assertEqual(registration_data["registration_status"], "Pending")
        self.assertEqual(registration_data["payment_status"], "Pending")
        registration.insert.assert_called_once_with(ignore_permissions=True)
        registration.submit.assert_called_once_with()

    def test_group_booking_creates_pending_registration_per_attendee(self):
        attendee_docs = [
            Mock(name="TEST-ATTENDEE-ONE"),
            Mock(name="TEST-ATTENDEE-TWO"),
        ]
        attendee_docs[0].name = "TEST-ATTENDEE-ONE"
        attendee_docs[1].name = "TEST-ATTENDEE-TWO"
        registrations = [
            Mock(name="REG-GROUP-ONE", total_amount=500),
            Mock(name="REG-GROUP-TWO", total_amount=500),
        ]
        registrations[0].name = "REG-GROUP-ONE"
        registrations[1].name = "REG-GROUP-TWO"
        get_doc_results = [
            attendee_docs[0],
            registrations[0],
            attendee_docs[1],
            registrations[1],
        ]

        def get_value(doctype, name, fieldname, **kwargs):
            if doctype == "Managed Event":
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
            frappe,
            "get_all",
            return_value=[],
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
        self.assertEqual(
            result["registration_names"],
            ["REG-GROUP-ONE", "REG-GROUP-TWO"],
        )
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
        self.assertTrue(
            all(
                "booking_person" not in doc
                and "booking_email" not in doc
                and "attendee_email" not in doc
                for doc in registration_docs
            )
        )
        self.assertTrue(
            all(doc["registration_status"] == "Pending" for doc in registration_docs)
        )

    def test_payment_order_uses_server_total_and_saves_order_id(self):
        registration = frappe._dict(
            name="REG-PENDING",
            attendee="BUYER",
            ticket_type="TEST-TICKET",
            registration_status="Pending",
            payment_status="Pending",
            total_amount=250.25,
            event="TEST-EVENT",
        )
        client = Mock()
        client.order.create.return_value = {"id": "order_test"}
        settings = Mock(api_key="rzp_test_public")
        settings.get_password.return_value = "server-secret"
        settings.get_client.return_value = client

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(name="BUYER"),
        ), patch.object(
            frappe,
            "get_all",
            return_value=[registration],
        ), patch.object(
            frappe,
            "get_doc",
            return_value=settings,
        ), patch.object(
            frappe.db,
            "set_value",
        ) as set_value, patch.object(
            frappe.db,
            "get_value",
            return_value="Test Event",
        ):
            result = create_ticket_payment_order(["REG-PENDING"])

        client.order.create.assert_called_once_with(
            {
                "amount": 25025,
                "currency": "INR",
                "payment_capture": 0,
            }
        )
        set_value.assert_called_once_with(
            "Event Registration",
            "REG-PENDING",
            "razorpay_order_id",
            "order_test",
            update_modified=False,
        )
        self.assertEqual(result["key_id"], "rzp_test_public")
        self.assertNotIn("api_secret", result)

    def test_payment_callback_captures_payment_after_verifying_inventory(self):
        order_id = "order_test"
        payment_id = "pay_test"
        secret = "server-secret"
        signature = hmac.new(
            secret.encode(),
            f"{order_id}|{payment_id}".encode(),
            hashlib.sha256,
        ).hexdigest()
        registration_row = frappe._dict(
            name="REG-PENDING",
            attendee="BUYER",
            ticket_type="TEST-TICKET",
            registration_status="Pending",
            payment_status="Pending",
            razorpay_order_id=order_id,
            total_amount=125,
        )
        client = Mock()
        client.payment.fetch.return_value = {
            "order_id": order_id,
            "amount": 12500,
            "currency": "INR",
            "status": "authorized",
        }
        client.payment.capture.return_value = {
            "order_id": order_id,
            "amount": 12500,
            "currency": "INR",
            "status": "captured",
        }
        settings = Mock(api_key="rzp_test_public")
        settings.get_password.return_value = secret
        settings.get_client.return_value = client
        registration = Mock()

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(name="BUYER"),
        ), patch.object(
            frappe,
            "get_all",
            return_value=[registration_row],
        ), patch.object(
            frappe,
            "get_doc",
            side_effect=[settings, registration],
        ), patch.object(
            frappe.db,
            "sql",
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                "TEST-TICKET",
                frappe._dict(
                    ticket_capacity=5,
                    event="TEST-EVENT",
                ),
                0,
            ],
        ), patch.object(
            frappe.db,
            "count",
            return_value=0,
        ), patch.object(
            registration_api,
            "_ensure_registration_qr",
        ) as ensure_qr, patch.object(
            registration_api,
            "_queue_paid_registration_emails",
        ) as queue_emails:
            result = verify_ticket_payment(
                ["REG-PENDING"],
                order_id,
                payment_id,
                signature,
            )

        self.assertIsNone(result)
        client.payment.fetch.assert_called_once_with(payment_id)
        client.payment.capture.assert_called_once_with(
            payment_id,
            12500,
            {"currency": "INR"},
        )
        self.assertEqual(registration.payment_status, "Paid")
        self.assertEqual(registration.registration_status, "Confirmed")
        registration.save.assert_called_once_with(ignore_permissions=True)
        ensure_qr.assert_called_once_with(registration)
        queue_emails.assert_called_once_with(registration)

    def test_payment_callback_rejects_an_invalid_signature(self):
        registration_row = frappe._dict(
            name="REG-PENDING",
            attendee="BUYER",
            ticket_type="TEST-TICKET",
            registration_status="Pending",
            payment_status="Pending",
            razorpay_order_id="order_test",
            total_amount=125,
        )
        settings = Mock(api_key="rzp_test_public")
        settings.get_password.return_value = "server-secret"

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(name="BUYER"),
        ), patch.object(
            frappe,
            "get_all",
            return_value=[registration_row],
        ), patch.object(
            frappe,
            "get_doc",
            return_value=settings,
        ), patch.object(
            settings,
            "get_client",
        ) as get_client:
            with self.assertRaises(frappe.PermissionError):
                verify_ticket_payment(
                    ["REG-PENDING"],
                    "order_test",
                    "pay_test",
                    "invalid-signature",
                )

        get_client.assert_not_called()

    def test_only_event_organizers_can_mark_group_paid(self):
        with patch.object(
            frappe,
            "get_roles",
            return_value=["System Manager"],
        ), patch.object(
            frappe,
            "get_all",
            return_value=[
                frappe._dict(
                    name="REG-1",
                    event="TEST-EVENT",
                    ticket_type="TEST-TICKET",
                    registration_status="Pending",
                    payment_status="Pending",
                ),
                frappe._dict(
                    name="REG-2",
                    event="TEST-EVENT",
                    ticket_type="TEST-TICKET",
                    registration_status="Pending",
                    payment_status="Pending",
                ),
            ],
        ), patch.object(
            frappe,
            "get_doc",
        ) as get_doc:
            with patch.object(frappe.db, "sql"), patch.object(
                frappe.db,
                "get_value",
                side_effect=[
                    "TEST-TICKET",
                    frappe._dict(
                        ticket_capacity=5,
                        event="TEST-EVENT",
                    ),
                    0,
                ],
            ), patch.object(
                frappe.db,
                "count",
                return_value=0,
            ), patch.object(
                registration_api,
                "_queue_paid_registration_emails",
            ):
                first = Mock()
                second = Mock()
                first.registration_status = "Pending"
                second.registration_status = "Pending"
                get_doc.side_effect = [first, second]
                result = mark_ticket_group_paid(["REG-1", "REG-2"])

        self.assertIsNone(result)
        self.assertEqual(first.payment_status, "Paid")
        self.assertEqual(first.registration_status, "Confirmed")
        self.assertEqual(second.payment_status, "Paid")
        self.assertEqual(second.registration_status, "Confirmed")
        first.save.assert_called_once_with(ignore_permissions=True)
        second.save.assert_called_once_with(ignore_permissions=True)

    def test_group_details_do_not_confirm_unpaid_tickets_or_expose_qrs(self):
        registration_rows = [
            frappe._dict(
                name="REG-PAID",
                owner=frappe.session.user,
                attendee="ATTENDEE-ONE",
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
                owner=frappe.session.user,
                attendee="ATTENDEE-TWO",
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
        registration_names = ["REG-PAID", "REG-PENDING"]

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="ATTENDEE-ONE",
                attendee_email="one@example.com",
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
            result = get_ticket_group_details(registration_names)

        self.assertEqual(result["payment_status"], "Pending")
        self.assertEqual(
            [ticket["registration_status"] for ticket in result["tickets"]],
            ["Confirmed", "Pending"],
        )
        self.assertEqual(
            [ticket["has_qr_code"] for ticket in result["tickets"]],
            [True, False],
        )

    def test_group_details_reject_another_users_booking(self):
        registration = frappe._dict(
            name="OTHER-REGISTRATION",
            attendee="OTHER-ATTENDEE",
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
                get_ticket_group_details(["OTHER-REGISTRATION"])

    def test_paid_group_repairs_missing_qr_tokens_and_images(self):
        registration_rows = [
            frappe._dict(
                name="REG-PAID-ONE",
                owner=frappe.session.user,
                attendee="ATTENDEE-ONE",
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
                owner=frappe.session.user,
                attendee="ATTENDEE-TWO",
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
        registration_names = ["REG-PAID-ONE", "REG-PAID-TWO"]

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="ATTENDEE-ONE",
                attendee_email="one@example.com",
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
            result = get_ticket_group_details(registration_names)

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

    def test_single_pending_payment_registration_does_not_show_its_qr(self):
        registration = frappe._dict(
            name="REG-SINGLE",
            attendee="ATTENDEE-ONE",
            event="TEST-EVENT",
            ticket_type="TEST-TICKET",
            registration_status="Confirmed",
            payment_status="Pending",
            ticket_price=500,
            total_amount=500,
            qr_code="/files/single-ticket.png",
            qr_code_token="single-ticket-qr",
        )

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="ATTENDEE-ONE",
                attendee_email="one@example.com",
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
            result = get_ticket_group_details(["REG-SINGLE"])

        self.assertEqual(result["payment_status"], "Pending")
        self.assertEqual(
            result["tickets"][0]["has_qr_code"],
            False,
        )

    def test_existing_single_pending_ticket_remains_pending_without_a_qr(self):
        registration_row = frappe._dict(
            name="REG-LEGACY-SINGLE",
            attendee="ATTENDEE-ONE",
            event="TEST-EVENT",
            ticket_type="TEST-TICKET",
            registration_status="Pending",
            payment_status="Pending",
            ticket_price=500,
            total_amount=500,
            qr_code_token=None,
        )

        with patch.object(
            registration_api,
            "_get_or_create_current_user_attendee",
            return_value=frappe._dict(
                name="ATTENDEE-ONE",
                attendee_email="one@example.com",
            ),
        ), patch.object(
            frappe,
            "get_all",
            return_value=[registration_row],
        ), patch.object(
            frappe,
            "get_doc",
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
            result = get_ticket_group_details(["REG-LEGACY-SINGLE"])

        get_doc.assert_not_called()
        self.assertEqual(
            result["tickets"][0]["registration_status"],
            "Pending",
        )
        self.assertEqual(
            result["tickets"][0]["has_qr_code"],
            False,
        )

    def test_user_cannot_view_friend_ticket(self):
        registration = frappe._dict(
            name="FRIEND-REGISTRATION",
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
            return_value=attendee,
        ):
            with self.assertRaises(frappe.ValidationError):
                get_ticket_details(registration.name)

    def test_user_cannot_view_another_users_ticket(self):
        registration = frappe._dict(
            name="OTHER-REGISTRATION",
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
            side_effect=[
                frappe._dict(
                    ticket_capacity=1,
                    event="TEST-EVENT",
                ),
                0,
            ],
        ), patch.object(
            frappe.db,
            "count",
            return_value=1
        ) as count:
            with self.assertRaises(frappe.ValidationError):
                registration.check_ticket_capacity()
        self.assertEqual(count.call_args.kwargs["filters"]["payment_status"], "Paid")

    def test_payment_is_rejected_when_paid_ticket_capacity_is_full(self):
        registration = frappe._dict(
            ticket_type="TEST-TICKET",
            payment_status="Pending",
        )

        with patch.object(frappe.db, "sql"), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                "TEST-TICKET",
                frappe._dict(
                    ticket_capacity=1,
                    event="TEST-EVENT",
                ),
                0,
            ],
        ), patch.object(
            frappe.db,
            "count",
            return_value=1,
        ):
            with self.assertRaises(frappe.ValidationError):
                registration_api._lock_and_check_ticket_capacity([registration])

    def test_unlimited_event_capacity_is_not_enforced(self):
        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "name": "TEST-UNLIMITED-REGISTRATION",
            "ticket_type": "TEST-TICKET",
            "registration_status": "Pending"
        })

        with patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                frappe._dict(ticket_capacity=0, event="TEST-EVENT"),
                1,
            ],
        ), patch.object(frappe.db, "count") as count:
            registration.check_ticket_capacity()

        count.assert_not_called()

    def test_payment_is_allowed_for_unlimited_event_capacity(self):
        registration = frappe._dict(
            ticket_type="TEST-TICKET",
            payment_status="Pending",
        )

        with patch.object(frappe.db, "sql"), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                "TEST-TICKET",
                frappe._dict(ticket_capacity=0, event="TEST-EVENT"),
                1,
            ],
        ), patch.object(frappe.db, "count") as count:
            registration_api._lock_and_check_ticket_capacity([registration])

        count.assert_not_called()

    def test_free_ticket_is_rejected(self):
        registration = frappe.get_doc({
            "doctype": "Event Registration",
            "ticket_price": 0,
        })

        with self.assertRaises(frappe.ValidationError):
            registration.check_ticket_is_paid()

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
            "session",
            frappe._dict(user="gate.staff@example.com"),
        ), patch.object(
            frappe, "get_all", return_value=["System Manager"]
        ):
            with self.assertRaises(frappe.ValidationError):
                check_in_with_qr("test_qr_token")

    def test_guest_cannot_check_in(self):
        with patch.object(
            frappe,
            "session",
            frappe._dict(user="Guest"),
        ), patch.object(
            frappe, "get_all"
        ) as get_roles:
            with self.assertRaises(frappe.ValidationError):
                check_in_with_qr("test_qr_token")

        get_roles.assert_not_called()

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

        with patch.object(frappe, "session", frappe._dict(user="gate.staff@example.com")), patch.object(
            frappe, "get_all", return_value=["Gate staff"]
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                "TEST-REG-001",
                frappe._dict(
                    start_date="2026-12-01",
                    end_date="2026-12-31",
                ),
                "TEST-REG-001",
                frappe._dict(name="CHECKIN-1", gate="Gate A"),
            ],
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration
        ):
            with self.assertRaisesRegex(
                frappe.ValidationError,
                "This attendee has already checked in today at Gate A.",
            ):
                check_in_with_qr(valid_token, "Gate A")

    def test_unpaid_registration_cannot_check_in(self):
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
            "session",
            frappe._dict(user="gate.staff@example.com"),
        ), patch.object(
            frappe, "get_all", return_value=["Gate staff"]
        ), patch.object(
            frappe.db,
            "get_value",
            return_value=registration.name,
        ), patch.object(
            frappe,
            "get_doc",
            return_value=registration
        ), patch.object(
            frappe.db,
            "set_value"
        ):
            with self.assertRaises(frappe.ValidationError):
                check_in_with_qr(valid_token, "Gate A")

    def test_daily_checkin_allows_a_new_checkin_on_each_event_day(self):
        registration = frappe._dict(
            name="TEST-REG-DAILY",
            attendee="TEST-ATTENDEE",
            event="TEST-EVENT",
            payment_status="Paid",
            registration_status="Confirmed",
        )
        event = frappe._dict(
            start_date="2026-12-01",
            end_date="2026-12-31",
        )
        checkin_doc = Mock()

        with patch.object(
            frappe.utils,
            "now_datetime",
            side_effect=[
                datetime(2026, 12, 23, 9, 0),
                datetime(2026, 12, 24, 9, 0),
            ],
        ), patch.object(
            frappe.db,
            "get_value",
            side_effect=[
                event,
                registration.name,
                None,
                event,
                registration.name,
                None,
            ],
        ), patch.object(
            frappe,
            "get_doc",
            return_value=checkin_doc,
        ) as get_doc, patch.object(
            frappe.db,
            "set_value",
        ) as set_value:
            first = registration_document._record_daily_checkin(
                registration, "Gate A"
            )
            second = registration_document._record_daily_checkin(
                registration, "Gate B"
            )

        self.assertEqual(str(first.checkin_date), "2026-12-23")
        self.assertEqual(first.gate, "Gate A")
        self.assertEqual(str(second.checkin_date), "2026-12-24")
        self.assertEqual(second.gate, "Gate B")
        self.assertEqual(get_doc.call_count, 2)
        self.assertEqual(set_value.call_count, 2)

    def test_my_bookings_only_include_authenticated_attendees(self):
        registration_rows = [
            frappe._dict(
                name="BUYER-REGISTRATION",
                attendee="BUYER-ATTENDEE",
                attendee_email="buyer@example.com",
                payment_status="Paid",
                qr_code_token="buyer-qr",
            ),
            frappe._dict(
                name="FRIEND-REGISTRATION",
                attendee="FRIEND-ATTENDEE",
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
            side_effect=[
                [frappe._dict(
                    name="BUYER-ATTENDEE",
                    attendee_email="buyer@example.com",
                )],
                [registration_rows[0]],
            ],
        ) as get_all, patch(
            "event_management.event_management.doctype.event_registration.event_registration.add_attendee_details",
            return_value=[registration_rows[0]],
        ):
            result = get_my_registrations()

        self.assertEqual(
            [row.name for row in result],
            ["BUYER-REGISTRATION"],
        )
        self.assertTrue(all(row.has_qr_code for row in result))
        self.assertTrue(
            all("qr_code_token" not in row for row in result)
        )
        self.assertEqual(
            get_all.call_args.kwargs["or_filters"],
            [
                ["owner", "=", frappe.session.user],
                ["attendee", "in", ["BUYER-ATTENDEE"]],
            ],
        )

    def test_my_bookings_include_registrations_owned_by_current_user(self):
        registration = frappe._dict(
            name="OWNED-REGISTRATION",
            attendee="FRIEND-ATTENDEE",
            event="FUTURE-EVENT",
            payment_status="Paid",
            registration_status="Confirmed",
            qr_code_token="owned-qr",
        )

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
            return_value=[],
        ), patch.object(
            frappe,
            "get_all",
            side_effect=[
                [frappe._dict(
                    name="FRIEND-ATTENDEE",
                    attendee_email="buyer@example.com",
                )],
                [registration],
                [],
            ],
        ), patch(
            "event_management.event_management.doctype.event_registration.event_registration.add_attendee_details",
            return_value=[registration],
        ):
            result = get_my_registrations()

        self.assertEqual([row.name for row in result], ["OWNED-REGISTRATION"])

    def test_my_bookings_hide_qr_for_unpaid_registration(self):
        registration = frappe._dict(
            name="PENDING-REGISTRATION",
            attendee="BUYER-ATTENDEE",
            event="FUTURE-EVENT",
            attendee_email="buyer@example.com",
            payment_status="Pending",
            registration_status="Pending",
            qr_code_token="pending-qr",
        )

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
            side_effect=[
                [frappe._dict(
                    name="BUYER-ATTENDEE",
                    attendee_email="buyer@example.com",
                )],
                [registration],
                [],
            ],
        ), patch(
            "event_management.event_management.doctype.event_registration.event_registration.add_attendee_details",
            return_value=[registration],
        ):
            result = get_my_registrations()

        self.assertFalse(result[0].has_qr_code)
        self.assertNotIn("qr_code_token", result[0])

    def test_my_bookings_only_allow_cancellation_before_event_start(self):
        registrations = [
            frappe._dict(
                name="FUTURE-REGISTRATION",
                event="FUTURE-EVENT",
                registration_status="Confirmed",
                payment_status="Paid",
                qr_code_token="future-qr",
            ),
            frappe._dict(
                name="PAST-REGISTRATION",
                event="PAST-EVENT",
                registration_status="Confirmed",
                payment_status="Paid",
                qr_code_token="past-qr",
            ),
            frappe._dict(
                name="CHECKED-IN-REGISTRATION",
                event="FUTURE-EVENT",
                registration_status="Checked In",
                payment_status="Paid",
                qr_code_token="checked-in-qr",
            ),
        ]
        events = [
            frappe._dict(
                name="FUTURE-EVENT",
                start_date="2027-01-02",
                start_time="10:00:00",
            ),
            frappe._dict(
                name="PAST-EVENT",
                start_date="2027-01-01",
                start_time="10:00:00",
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
            side_effect=[
                [frappe._dict(
                    name="BUYER-ATTENDEE",
                    attendee_email="buyer@example.com",
                )],
                registrations,
                events,
            ],
        ), patch(
            "event_management.event_management.doctype.event_registration.event_registration.add_attendee_details",
            side_effect=lambda rows: rows,
        ), patch.object(
            frappe.utils,
            "now_datetime",
            return_value=frappe.utils.get_datetime("2027-01-01 12:00:00"),
        ):
            result = get_my_registrations()

        can_cancel_by_name = {row.name: row.can_cancel for row in result}
        self.assertTrue(can_cancel_by_name["FUTURE-REGISTRATION"])
        self.assertFalse(can_cancel_by_name["PAST-REGISTRATION"])
        self.assertFalse(can_cancel_by_name["CHECKED-IN-REGISTRATION"])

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

    def test_user_cannot_cancel_friend_ticket(self):
        registration = frappe._dict(
            name="TEST-CANCEL-REGISTRATION",
            attendee="FRIEND-ATTENDEE",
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
        ):
            with self.assertRaises(frappe.ValidationError):
                cancel_my_registration(registration.name)

    def test_other_user_cannot_cancel_booking(self):
        registration = frappe._dict(
            name="TEST-OTHER-REGISTRATION",
            attendee="OTHER-ATTENDEE",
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

    def test_registration_owner_can_cancel_multi_attendee_registration(self):
        registration = frappe._dict(
            name="TEST-OWNED-REGISTRATION",
            attendee="FRIEND-ATTENDEE",
            owner=frappe.session.user,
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

        self.assertIsNone(result)
        set_value.assert_called_once()

    def test_authenticated_attendee_can_cancel_legacy_registration(self):
        registration = frappe._dict(
            name="TEST-LEGACY-REGISTRATION",
            attendee="BUYER-ATTENDEE",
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

        self.assertIsNone(result)
        set_value.assert_called_once()

    def test_invalid_qr_token_is_rejected(self):
        with patch.object(
            frappe,
            "get_roles",
            return_value=["Gate Staff"]
        ):
            with self.assertRaises(frappe.ValidationError):
                check_in_with_qr("invalid_qr_token")
