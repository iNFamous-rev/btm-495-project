"""Reporting: statistics and printing."""
from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models import Contract, Client, Invoice, Equipment
from app.decorators import advisor_required
from datetime import date, timedelta
from sqlalchemy import func

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/")
@login_required
@advisor_required
def index():
    return render_template("reports/index.html")


@reports_bp.route("/statistics")
@login_required
@advisor_required
def statistics():
    today = date.today()
    active_contracts = Contract.query.filter_by(status="active").count()
    expired = Contract.query.filter_by(status="expired").count()
    terminated = Contract.query.filter_by(status="terminated").count()
    clients_total = Client.query.count()
    by_type = db.session.query(Client.client_type, func.count(Client.id)).group_by(Client.client_type).all()
    invoices_pending = Invoice.query.filter_by(status="pending").count()
    invoices_paid = Invoice.query.filter_by(status="paid").count()
    revenue = sum(float(inv.total) for inv in Invoice.query.filter_by(status="paid").all())
    equipment_by_type = db.session.query(Equipment.equipment_type, func.count(Equipment.id)).group_by(Equipment.equipment_type).all()
    equipment_by_status = db.session.query(Equipment.status, func.count(Equipment.id)).group_by(Equipment.status).all()
    expiring_30 = Contract.query.filter(
        Contract.status == "active",
        Contract.end_date >= today,
        Contract.end_date <= today + timedelta(days=30),
    ).count()
    return render_template(
        "reports/statistics.html",
        active_contracts=active_contracts,
        expired=expired,
        terminated=terminated,
        clients_total=clients_total,
        by_type=dict(by_type),
        invoices_pending=invoices_pending,
        invoices_paid=invoices_paid,
        revenue=revenue,
        equipment_by_type=dict(equipment_by_type),
        equipment_by_status=dict(equipment_by_status),
        expiring_30=expiring_30,
    )