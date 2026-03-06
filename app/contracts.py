"""Contract workflows: open, renew, terminate, history."""
from datetime import date, timedelta
from decimal import Decimal
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Contract, Client, Order, LineOrder
from app.decorators import advisor_required

contracts_bp = Blueprint("contracts", __name__)


def _generate_contract_number():
    """Generate unique contract number."""
    from datetime import datetime
    prefix = "ABN"
    year = datetime.now().strftime("%Y")
    last = Contract.query.filter(Contract.contract_number.like(f"{prefix}-{year}-%")).order_by(Contract.id.desc()).first()
    n = (int(last.contract_number.split("-")[-1]) + 1) if last else 1
    return f"{prefix}-{year}-{n:05d}"


def _add_months(start_date, months):
    """Add months to a date, keeping the day (capped to last day of month)."""
    month = start_date.month - 1 + months
    year = start_date.year + month // 12
    month = month % 12 + 1
    # Last day of target month
    if month == 12:
        next_first = date(year + 1, 1, 1)
    else:
        next_first = date(year, month + 1, 1)
    last_day = next_first - timedelta(days=1)
    day = min(start_date.day, last_day.day)
    return date(year, month, day)


@contracts_bp.route("/")
@login_required
def list_contracts():
    if current_user.is_advisor:
        status_filter = request.args.get("status", "active")
        q = Contract.query
        if status_filter == "expired":
            from sqlalchemy import or_, and_
            q = q.filter(
                or_(
                    and_(Contract.status == "active", Contract.end_date < date.today()),
                    Contract.status == "expired",
                )
            )
        elif status_filter != "all":
            q = q.filter_by(status=status_filter)
        contracts = q.order_by(Contract.start_date.desc()).all()
        return render_template("contracts/list.html", contracts=contracts, status_filter=status_filter)
    else:
        client = current_user.client
        if not client:
            return render_template("contracts/list.html", contracts=[])
        contracts = client.contracts.order_by(Contract.start_date.desc()).all()
        return render_template("contracts/list.html", contracts=contracts, status_filter="all")


@contracts_bp.route("/open", methods=["GET", "POST"])
@login_required
@advisor_required
def open_contract():
    if request.method == "GET":
        clients = Client.query.order_by(Client.name).all()
        preselected_id = request.args.get("client_id", type=int)
        return render_template("contracts/open.html", clients=clients, preselected_id=preselected_id)
    client_id = request.form.get("client_id", type=int)
    monthly_fee = request.form.get("monthly_fee", type=float)
    notes = request.form.get("notes", "").strip()
    length_choice = request.form.get("contract_length_choice", "12")
    custom_months = request.form.get("custom_months", type=int)
    if length_choice == "custom" and custom_months is not None:
        contract_months = max(1, min(120, custom_months))  # 1–120 months
    else:
        contract_months = 12
    if not client_id or monthly_fee is None or monthly_fee < 0:
        flash("Client and valid monthly fee are required.", "danger")
        return redirect(url_for("contracts.open_contract"))
    client = Client.query.get_or_404(client_id)
    start = date.today()
    end = _add_months(start, contract_months)
    annual_fee = Decimal(str(monthly_fee)) * 12  # reference annual rate
    contract = Contract(
        client_id=client_id,
        contract_number=_generate_contract_number(),
        start_date=start,
        end_date=end,
        status="active",
        monthly_fee=Decimal(str(monthly_fee)),
        annual_fee=annual_fee,
        notes=notes or None,
    )
    db.session.add(contract)
    db.session.flush()
    order = Order(contract_id=contract.id, order_date=start, status="active")
    db.session.add(order)
    db.session.commit()
    flash(f"Contract {contract.contract_number} opened for {client.name} (Order inscribes contract).", "success")
    return redirect(url_for("contracts.detail", contract_id=contract.id))


@contracts_bp.route("/<int:contract_id>")
@login_required
def detail(contract_id):
    contract = Contract.query.get_or_404(contract_id)
    if current_user.is_client and (not current_user.client_id or current_user.client_id != contract.client_id):
        flash("Access denied.", "danger")
        return redirect(url_for("main.dashboard"))
    current_assignments = [a for a in contract.equipment_assignments if a.returned_at is None]
    return render_template("contracts/detail.html", contract=contract, current_assignments=current_assignments)


@contracts_bp.route("/<int:contract_id>/renew", methods=["GET", "POST"])
@login_required
@advisor_required
def renew(contract_id):
    contract = Contract.query.get_or_404(contract_id)
    if contract.status != "active":
        flash("Only active contracts can be renewed.", "danger")
        return redirect(url_for("contracts.detail", contract_id=contract_id))
    if request.method == "GET":
        return render_template("contracts/renew.html", contract=contract)
    # Create new contract, mark old as renewed; Order inscribes new contract
    start = contract.end_date + timedelta(days=1)
    end = _add_months(start, 12)
    new_contract = Contract(
        client_id=contract.client_id,
        contract_number=_generate_contract_number(),
        start_date=start,
        end_date=end,
        status="active",
        monthly_fee=contract.monthly_fee,
        annual_fee=contract.annual_fee,
        notes=contract.notes,
    )
    db.session.add(new_contract)
    db.session.flush()
    order = Order(contract_id=new_contract.id, order_date=start, status="active")
    db.session.add(order)
    contract.status = "renewed"
    contract.superseded_by_id = new_contract.id
    db.session.commit()
    flash(f"Contract renewed as {new_contract.contract_number}.", "success")
    return redirect(url_for("contracts.detail", contract_id=new_contract.id))


@contracts_bp.route("/<int:contract_id>/terminate", methods=["GET", "POST"])
@login_required
@advisor_required
def terminate(contract_id):
    from datetime import datetime
    contract = Contract.query.get_or_404(contract_id)
    if contract.status not in ("active", "expired"):
        flash("Contract cannot be terminated.", "danger")
        return redirect(url_for("contracts.detail", contract_id=contract_id))
    if request.method == "GET":
        return render_template("contracts/terminate.html", contract=contract)
    contract.status = "terminated"
    contract.terminated_at = datetime.utcnow()
    # Release equipment
    for a in contract.equipment_assignments.filter_by(returned_at=None):
        a.returned_at = datetime.utcnow()
        a.equipment.status = "available"
    db.session.commit()
    flash("Contract terminated. Contract history preserved.", "success")
    return redirect(url_for("contracts.detail", contract_id=contract_id))


@contracts_bp.route("/history/<int:client_id>")
@login_required
def history(client_id):
    client = Client.query.get_or_404(client_id)
    if current_user.is_client and current_user.client_id != client_id:
        flash("Access denied.", "danger")
        return redirect(url_for("main.dashboard"))
    contracts = client.contracts.order_by(Contract.start_date.desc()).all()
    return render_template("contracts/history.html", client=client, contracts=contracts)
