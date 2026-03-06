"""Billing: generate invoices, GST/QST, payment methods, tax receipts."""
from datetime import date, timedelta
from decimal import Decimal
from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file, current_app
from flask_login import login_required, current_user
from app import db
from app.models import Invoice, Contract, TaxReceipt, LineInvoice, Tax, CreditCard, Cash, DirectWithdrawal, AccessHistory
from app.decorators import advisor_required
import io

invoices_bp = Blueprint("invoices", __name__)

PAYMENT_METHODS = ["credit_card", "cash", "direct_withdrawal"]


def _invoice_number():
    from datetime import datetime
    y = datetime.now().strftime("%Y")
    last = Invoice.query.filter(Invoice.invoice_number.like(f"INV-{y}-%")).order_by(Invoice.id.desc()).first()
    n = (int(last.invoice_number.split("-")[-1]) + 1) if last else 1
    return f"INV-{y}-{n:05d}"


def _receipt_number():
    from datetime import datetime
    y = datetime.now().strftime("%Y")
    last = TaxReceipt.query.filter(TaxReceipt.receipt_number.like(f"RCP-{y}-%")).order_by(TaxReceipt.id.desc()).first()
    n = (int(last.receipt_number.split("-")[-1]) + 1) if last else 1
    return f"RCP-{y}-{n:05d}"


@invoices_bp.route("/")
@login_required
def list_invoices():
    if current_user.is_advisor:
        contracts = Contract.query.filter_by(status="active").all()
        contract_id = request.args.get("contract_id", type=int)
        invoices = []
        if contract_id:
            invoices = Invoice.query.filter_by(contract_id=contract_id).order_by(Invoice.issue_date.desc()).all()
        else:
            invoices = Invoice.query.order_by(Invoice.issue_date.desc()).limit(100).all()
        return render_template("invoices/list.html", invoices=invoices, contracts=contracts, selected_contract_id=contract_id)
    else:
        if not current_user.client_id:
            return render_template("invoices/list.html", invoices=[])
        invoices = (
            Invoice.query.join(Contract)
            .filter(Contract.client_id == current_user.client_id)
            .order_by(Invoice.issue_date.desc())
            .all()
        )
        return render_template("invoices/list.html", invoices=invoices, contracts=[], selected_contract_id=None)


@invoices_bp.route("/generate", methods=["GET", "POST"])
@login_required
@advisor_required
def generate():
    if request.method == "GET":
        contracts = Contract.query.filter_by(status="active").all()
        return render_template("invoices/generate.html", contracts=contracts)
    contract_id = request.form.get("contract_id", type=int)
    billing_type = request.form.get("billing_type")  # monthly | annual
    if not contract_id or billing_type not in ("monthly", "annual"):
        flash("Select contract and billing type (monthly or annual).", "danger")
        return redirect(url_for("invoices.generate"))
    contract = Contract.query.get_or_404(contract_id)
    today = date.today()
    if billing_type == "monthly":
        period_start = today.replace(day=1)
        if today.month == 12:
            period_end = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            period_end = period_start.replace(month=period_start.month + 1) - timedelta(days=1)
        subtotal = float(contract.monthly_fee)
    else:
        period_start = contract.start_date
        period_end = contract.end_date
        subtotal = float(contract.annual_fee)
    due = today + timedelta(days=30)
    gst = round(subtotal * current_app.config["GST_RATE"], 2)
    qst = round(subtotal * current_app.config["QST_RATE"], 2)
    total = round(subtotal + gst + qst, 2)
    gst_tax = Tax.query.filter_by(name="GST").first()
    qst_tax = Tax.query.filter_by(name="QST").first()
    if not gst_tax:
        gst_tax = Tax(name="GST", rate=Decimal("0.05"))
        db.session.add(gst_tax)
        db.session.flush()
    if not qst_tax:
        qst_tax = Tax(name="QST", rate=Decimal("0.09975"))
        db.session.add(qst_tax)
        db.session.flush()
    inv = Invoice(
        contract_id=contract_id,
        invoice_number=_invoice_number(),
        issue_date=today,
        due_date=due,
        period_start=period_start,
        period_end=period_end,
        billing_type=billing_type,
        status="pending",
    )
    db.session.add(inv)
    db.session.flush()
    desc = "Internet subscription" + (" (monthly)" if billing_type == "monthly" else " (annual)")
    access = AccessHistory(
        contract_id=contract_id,
        period_start=period_start,
        period_end=period_end,
        description=desc,
        amount=Decimal(str(subtotal)),
    )
    db.session.add(access)
    db.session.flush()
    line = LineInvoice(
        invoice_id=inv.id,
        access_history_id=access.id,
        description=desc,
        amount=Decimal(str(subtotal)),
        gst_tax_id=gst_tax.id,
        qst_tax_id=qst_tax.id,
        gst_amount=Decimal(str(gst)),
        qst_amount=Decimal(str(qst)),
    )
    db.session.add(line)
    db.session.commit()
    flash(f"Invoice {inv.invoice_number} generated. Total: ${total:.2f} (GST 5%, QST 9.975%).", "success")
    return redirect(url_for("invoices.detail", invoice_id=inv.id))


@invoices_bp.route("/<int:invoice_id>")
@login_required
def detail(invoice_id):
    inv = Invoice.query.get_or_404(invoice_id)
    if current_user.is_client:
        if not current_user.client_id or inv.contract.client_id != current_user.client_id:
            flash("Access denied.", "danger")
            return redirect(url_for("invoices.list_invoices"))
    return render_template("invoices/detail.html", invoice=inv)


@invoices_bp.route("/<int:invoice_id>/pay", methods=["GET", "POST"])
@login_required
@advisor_required
def pay(invoice_id):
    from datetime import datetime
    inv = Invoice.query.get_or_404(invoice_id)
    if inv.status == "paid":
        flash("Invoice already paid.", "info")
        return redirect(url_for("invoices.detail", invoice_id=invoice_id))
    if request.method == "GET":
        return render_template("invoices/pay.html", invoice=inv, payment_methods=PAYMENT_METHODS)
    method = request.form.get("payment_method")
    if method not in PAYMENT_METHODS:
        flash("Invalid payment method.", "danger")
        return redirect(url_for("invoices.pay", invoice_id=invoice_id))
    inv.status = "paid"
    inv.paid_at = datetime.utcnow()
    amount = Decimal(str(inv.total))
    if method == "credit_card":
        pmt = CreditCard(invoice_id=inv.id, amount=amount)
    elif method == "cash":
        pmt = Cash(invoice_id=inv.id, amount=amount)
    else:
        pmt = DirectWithdrawal(invoice_id=inv.id, amount=amount)
    db.session.add(pmt)
    db.session.commit()
    flash("Payment recorded. All fees are non-refundable.", "success")
    return redirect(url_for("invoices.detail", invoice_id=invoice_id))


@invoices_bp.route("/<int:invoice_id>/tax-receipt", methods=["GET", "POST"])
@login_required
def tax_receipt(invoice_id):
    inv = Invoice.query.get_or_404(invoice_id)
    if current_user.is_client and (not current_user.client_id or inv.contract.client_id != current_user.client_id):
        flash("Access denied.", "danger")
        return redirect(url_for("invoices.list_invoices"))
    if inv.status != "paid":
        flash("Tax receipts are available for paid invoices only.", "warning")
        return redirect(url_for("invoices.detail", invoice_id=invoice_id))
    receipt = getattr(inv, "tax_receipt", None)
    if not receipt:
        receipt = TaxReceipt(invoice_id=inv.id, receipt_number=_receipt_number())
        db.session.add(receipt)
        db.session.commit()
    if request.args.get("download") == "1":
        buf = _render_receipt_pdf(receipt)
        return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=f"TaxReceipt-{receipt.receipt_number}.pdf")
    return render_template("invoices/tax_receipt.html", invoice=inv, receipt=receipt)


def _render_receipt_pdf(receipt):
    """Simple text-based receipt; can be replaced with ReportLab/WeasyPrint for real PDF."""
    inv = receipt.invoice
    c = inv.contract.client
    lines = [
        f"ABONNET Inc. - Tax Receipt",
        f"Receipt: {receipt.receipt_number}",
        f"Invoice: {inv.invoice_number}",
        f"Date: {receipt.issued_at.strftime('%Y-%m-%d')}",
        f"Client: {c.name}",
        f"Amount: ${float(inv.total):.2f} (GST: ${float(inv.gst_amount):.2f}, QST: ${float(inv.qst_amount):.2f})",
        "All fees are non-refundable.",
    ]
    buf = io.BytesIO("\n".join(lines).encode("utf-8"))
    buf.seek(0)
    return buf