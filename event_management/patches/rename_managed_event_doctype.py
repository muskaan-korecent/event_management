import frappe


def execute():
    old_name = "Managed event"
    new_name = "Managed Event"

    existing_name = frappe.db.get_value("DocType", old_name, "name")
    if existing_name == old_name:
        frappe.rename_doc(
            "DocType",
            old_name,
            new_name,
            force=True,
            show_alert=False,
            rebuild_search=False,
        )
