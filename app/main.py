"""Main routes: dashboard and home."""
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from datetime import date, timedelta
from app.models import Contract, Equipment, AccessHistory

main_bp = Blueprint("main", __name__)


@main_bp.route("/ping")
def ping():
    """Health check - if you see 'ISMS OK' in browser, the server is running."""
    return "ISMS OK", 200, {"Content-Type": "text/plain; charset=utf-8"}


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    if current_user.is_advisor:
        # Advisor: expiring contracts (next 90 days), equipment summary
        today = date.today()
        expiry_cutoff = today + timedelta(days=90)
        expiring = (
            Contract.query.filter(
                Contract.status == "active",
                Contract.end_date >= today,
                Contract.end_date <= expiry_cutoff,
            )
            .order_by(Contract.end_date.asc())
            .all()
        )
        active_contracts = Contract.query.filter_by(status="active").count()
        available_equipment = Equipment.query.filter_by(status="available").count()
        assigned_equipment = Equipment.query.filter_by(status="assigned").count()
        return render_template(
            "dashboard_advisor.html",
            expiring_contracts=expiring,
            active_contracts=active_contracts,
            available_equipment=available_equipment,
            assigned_equipment=assigned_equipment,
        )
    else:
        # Client portal: active leases and invoices link
        client = current_user.client
        if not client:
            return render_template("dashboard_client.html", contracts=[], client=None)
        active = [c for c in client.contracts if c.status == "active" and c.end_date >= date.today()]
        return render_template("dashboard_client.html", contracts=active, client=client)


@main_bp.route("/access-history")
@login_required
def access_history():
    """Client portal: view access history (UML)."""
    if not current_user.is_client or not current_user.client_id:
        return redirect(url_for("main.dashboard"))
    from app.models import Contract
    contract_ids = [c.id for c in Contract.query.filter_by(client_id=current_user.client_id).all()]
    records = AccessHistory.query.filter(AccessHistory.contract_id.in_(contract_ids)).order_by(AccessHistory.period_start.desc()).all() if contract_ids else []
    return render_template("access_history.html", records=records)
