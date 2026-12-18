"""Receive a confirmed Aproch test booking and create an ERPNext draft."""

import re
from decimal import Decimal

import frappe


RECEIPT = "NGS Aproch Booking"
BOOKING_ID = re.compile(r"SES-[0-9]{5,20}")


@frappe.whitelist(methods=["POST"])
def receive_booking(booking_id: str, amount_minor: int, currency: str):
    config = frappe.conf.get("ngs_aproch_test_booking") or {}
    user = config.get("user")
    if not user or user in {"Guest", "Administrator"} or frappe.session.user != user:
        frappe.throw("Aproch booking integration access is required.", frappe.PermissionError)

    if not BOOKING_ID.fullmatch(booking_id) or not 0 < amount_minor <= 2_147_483_647 or currency != "INR":
        frappe.throw("Invalid Aproch booking details.", frappe.ValidationError)

    fields = ("amount_minor", "currency", "invoice")
    existing = frappe.db.get_value(RECEIPT, booking_id, fields, as_dict=True)
    if existing:
        return _replay(existing, amount_minor, currency)

    # The receipt's primary key serializes concurrent deliveries of one booking.
    # The invoice and receipt are committed together by the POST transaction.
    frappe.db.savepoint("aproch_receipt")
    try:
        receipt = frappe.get_doc({
            "doctype": RECEIPT,
            "booking_id": booking_id,
            "amount_minor": amount_minor,
            "currency": currency,
        }).insert(ignore_permissions=True)
    except frappe.DuplicateEntryError:
        frappe.db.rollback(save_point="aproch_receipt")
        existing = frappe.db.get_value(RECEIPT, booking_id, fields, as_dict=True, for_update=True)
        if not existing:
            raise
        return _replay(existing, amount_minor, currency)

    company, customer, item = (config.get(key) for key in ("company", "customer", "item"))
    if not all((company, customer, item)):
        frappe.throw("Configure the Aproch test company, customer and item.", frappe.ValidationError)

    amount = Decimal(amount_minor) / 100
    invoice = frappe.get_doc({
        "doctype": "Sales Invoice",
        "company": company,
        "customer": customer,
        "currency": currency,
        "ignore_pricing_rule": 1,
        "disable_rounded_total": 1,
        "remarks": f"Aproch test booking {booking_id} (simulated payment)",
        "items": [{
            "item_code": item,
            "qty": 1,
            "rate": amount,
        }],
    }).insert(ignore_permissions=True)
    if Decimal(str(invoice.grand_total)) != amount:
        frappe.throw("The draft total differs from the confirmed Aproch amount.", frappe.ValidationError)
    receipt.db_set("invoice", invoice.name)
    return {"invoice": invoice.name, "created": True}


def _replay(receipt, amount_minor, currency):
    if receipt.amount_minor != amount_minor or receipt.currency != currency:
        frappe.throw("This booking was already received with different details.", frappe.ValidationError)
    if not receipt.invoice or not frappe.db.get_value("Sales Invoice", receipt.invoice, for_update=True):
        frappe.throw("The original draft invoice is missing. Resolve the booking receipt before replaying it.")
    return {"invoice": receipt.invoice, "created": False}
