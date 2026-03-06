"""Data models for ABONNET ISMS (UML-aligned)."""
from datetime import datetime, date
from decimal import Decimal
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


# ---------- Users ----------
class User(UserMixin, db.Model):
    """User account: Support Advisor (staff) or Client login."""
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'advisor' | 'client'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=True)

    client = db.relationship("Client", backref=db.backref("user", uselist=False))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_advisor(self):
        return self.role == "advisor"

    @property
    def is_client(self):
        return self.role == "client"


# ---------- Client hierarchy (base + Particular / Enterprise) ----------
class Client(db.Model):
    """Base Client class (UML). Subclasses: Particular, Enterprise."""
    __tablename__ = "clients"
    __mapper_args__ = {"polymorphic_on": "client_type"}
    id = db.Column(db.Integer, primary_key=True)
    client_type = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=True)
    address = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    contracts = db.relationship("Contract", backref="client", lazy="dynamic", order_by="Contract.start_date.desc()")

    def __str__(self):
        return f"{self.name} ({self.client_type})"


class Particular(Client):
    """Client type: individual/private (UML)."""
    __mapper_args__ = {"polymorphic_identity": "particular"}


class Enterprise(Client):
    """Client type: commercial / government (UML)."""
    __mapper_args__ = {"polymorphic_identity": "enterprise"}
    registration_number = db.Column(db.String(80), nullable=True)


# ---------- Contract (Client opens, cancels, renews, pays) ----------
class Contract(db.Model):
    """Contract: annual/custom lease. Inscribed by an Order (UML)."""
    __tablename__ = "contracts"
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=False)
    contract_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    monthly_fee = db.Column(db.Numeric(10, 2), nullable=False)
    annual_fee = db.Column(db.Numeric(10, 2), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    terminated_at = db.Column(db.DateTime, nullable=True)
    superseded_by_id = db.Column(db.Integer, db.ForeignKey("contracts.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    superseded_by = db.relationship("Contract", remote_side=[id], backref=db.backref("supersedes", uselist=False))
    order = db.relationship("Order", backref="contract", uselist=False)
    equipment_assignments = db.relationship("EquipmentAssignment", backref="contract", lazy="dynamic")
    invoices = db.relationship("Invoice", backref="contract", lazy="dynamic")
    access_history = db.relationship("AccessHistory", backref="contract", lazy="dynamic")

    @property
    def is_active(self):
        return self.status == "active" and date.today() <= self.end_date

    @property
    def days_until_expiry(self):
        if self.end_date and self.status == "active":
            return (self.end_date - date.today()).days
        return None


# ---------- Order workflow: Contract inscribed by Order; Line_Order predicts equipment ----------
class Order(db.Model):
    """Order inscribes a Contract (UML). One order per contract at creation."""
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    contract_id = db.Column(db.Integer, db.ForeignKey("contracts.id"), nullable=False)
    order_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active")

    line_orders = db.relationship("LineOrder", backref="order", lazy="dynamic")


class LineOrder(db.Model):
    """Line_Order: predicts Equipment needed for the Order (UML)."""
    __tablename__ = "line_orders"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    equipment_type = db.Column(db.String(20), nullable=False)  # 'computer' | 'modem'
    quantity = db.Column(db.Integer, nullable=False, default=1)
    notes = db.Column(db.String(200), nullable=True)


# ---------- Equipment & Supplier (Supplier delivers, satisfies Deliver) ----------
class Equipment(db.Model):
    """Equipment: Modems, Computers (UML)."""
    __tablename__ = "equipment"
    id = db.Column(db.Integer, primary_key=True)
    equipment_type = db.Column(db.String(20), nullable=False)
    serial_number = db.Column(db.String(80), unique=True, nullable=False, index=True)
    model = db.Column(db.String(120), nullable=True)
    status = db.Column(db.String(20), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    supplier = db.relationship("Supplier", backref="equipment")
    assignments = db.relationship("EquipmentAssignment", backref="equipment", lazy="dynamic")
    deliveries = db.relationship("Delivery", backref="equipment", lazy="dynamic")


class Supplier(db.Model):
    """Supplier: delivers equipment and satisfies the Deliver action (UML)."""
    __tablename__ = "suppliers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    contact_email = db.Column(db.String(120), nullable=True)
    contact_phone = db.Column(db.String(30), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    deliveries = db.relationship("Delivery", backref="supplier", lazy="dynamic")


class Delivery(db.Model):
    """Deliver: Supplier delivers equipment (satisfies Deliver action) (UML)."""
    __tablename__ = "deliveries"
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"), nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    contract_id = db.Column(db.Integer, db.ForeignKey("contracts.id"), nullable=False)
    delivered_at = db.Column(db.DateTime, default=datetime.utcnow)

    contract = db.relationship("Contract", backref=db.backref("deliveries", lazy="dynamic"))


class EquipmentAssignment(db.Model):
    """Assignment of equipment to contract (links Delivery to contract for tracking)."""
    __tablename__ = "equipment_assignments"
    id = db.Column(db.Integer, primary_key=True)
    contract_id = db.Column(db.Integer, db.ForeignKey("contracts.id"), nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    returned_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (db.UniqueConstraint("contract_id", "equipment_id", name="uq_contract_equipment"),)


# ---------- Access_History: feeds into Line_Invoice (UML) ----------
class AccessHistory(db.Model):
    """Access_History: records that Line_Invoice is made from (UML)."""
    __tablename__ = "access_history"
    id = db.Column(db.Integer, primary_key=True)
    contract_id = db.Column(db.Integer, db.ForeignKey("contracts.id"), nullable=False)
    period_start = db.Column(db.Date, nullable=False)
    period_end = db.Column(db.Date, nullable=False)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)

    line_invoices = db.relationship("LineInvoice", backref="access_history", lazy="dynamic")


# ---------- Tax (GST, QST) ----------
class Tax(db.Model):
    """Tax: Montreal GST 5%, QST 9.975% (UML)."""
    __tablename__ = "taxes"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False)
    rate = db.Column(db.Numeric(5, 4), nullable=False)  # 0.05, 0.09975


# ---------- Invoice composed of Line_Invoice; each line 0–2 Tax (UML) ----------
class Invoice(db.Model):
    """Invoice: composed of multiple Line_Invoice (UML)."""
    __tablename__ = "invoices"
    id = db.Column(db.Integer, primary_key=True)
    contract_id = db.Column(db.Integer, db.ForeignKey("contracts.id"), nullable=False)
    invoice_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    issue_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    period_start = db.Column(db.Date, nullable=False)
    period_end = db.Column(db.Date, nullable=False)
    billing_type = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    paid_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    non_refundable_note = db.Column(db.Text, default="All fees are non-refundable.")

    line_invoices = db.relationship("LineInvoice", backref="invoice", lazy="dynamic")
    payments = db.relationship("Payment", backref="invoice", lazy="dynamic")

    @property
    def subtotal(self):
        total = sum(float(li.amount) for li in self.line_invoices)
        return Decimal(str(round(total, 2)))

    @property
    def gst_total(self):
        return sum(float(li.gst_amount or 0) for li in self.line_invoices)

    @property
    def qst_total(self):
        return sum(float(li.qst_amount or 0) for li in self.line_invoices)

    @property
    def total(self):
        return self.subtotal + self.gst_total + self.qst_total

    @property
    def gst_amount(self):
        return self.gst_total

    @property
    def qst_amount(self):
        return self.qst_total

    @property
    def payment_method(self):
        p = self.payments.first() if hasattr(self.payments, "first") else (self.payments[0] if self.payments else None)
        return p.payment_type if p else None


class LineInvoice(db.Model):
    """Line_Invoice: one line of an Invoice; from Access_History; 0–2 Tax (UML)."""
    __tablename__ = "line_invoices"
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    access_history_id = db.Column(db.Integer, db.ForeignKey("access_history.id"), nullable=True)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    gst_tax_id = db.Column(db.Integer, db.ForeignKey("taxes.id"), nullable=True)
    qst_tax_id = db.Column(db.Integer, db.ForeignKey("taxes.id"), nullable=True)
    gst_amount = db.Column(db.Numeric(10, 2), nullable=True)
    qst_amount = db.Column(db.Numeric(10, 2), nullable=True)

    gst_tax = db.relationship("Tax", foreign_keys=[gst_tax_id])
    qst_tax = db.relationship("Tax", foreign_keys=[qst_tax_id])


# ---------- Payment hierarchy: Credit_Card, Cash, Direct_Withdrawal (UML) ----------
class Payment(db.Model):
    """Payment: base class. Subclasses: Credit_Card, Cash, Direct_Withdrawal (UML)."""
    __tablename__ = "payments"
    __mapper_args__ = {"polymorphic_on": "payment_type"}
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    paid_at = db.Column(db.DateTime, default=datetime.utcnow)
    payment_type = db.Column(db.String(30), nullable=False)


class CreditCard(Payment):
    __mapper_args__ = {"polymorphic_identity": "credit_card"}


class Cash(Payment):
    __mapper_args__ = {"polymorphic_identity": "cash"}


class DirectWithdrawal(Payment):
    __mapper_args__ = {"polymorphic_identity": "direct_withdrawal"}


# ---------- Tax receipt ----------
class TaxReceipt(db.Model):
    __tablename__ = "tax_receipts"
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    receipt_number = db.Column(db.String(40), unique=True, nullable=False)
    issued_at = db.Column(db.DateTime, default=datetime.utcnow)

    invoice = db.relationship("Invoice", backref=db.backref("tax_receipt", uselist=False))
