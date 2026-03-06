"""Equipment: inventory and delivery (assign to contract)."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Equipment, EquipmentAssignment, Contract, Supplier, Delivery
from app.decorators import advisor_required

equipment_bp = Blueprint("equipment", __name__)


@equipment_bp.route("/")
@login_required
@advisor_required
def list_equipment():
    eq_type = request.args.get("type")
    status = request.args.get("status")
    q = Equipment.query
    if eq_type in ("computer", "modem"):
        q = q.filter_by(equipment_type=eq_type)
    if status in ("available", "assigned", "maintenance"):
        q = q.filter_by(status=status)
    items = q.order_by(Equipment.equipment_type, Equipment.serial_number).all()
    return render_template("equipment/list.html", equipment=items, eq_type=eq_type, status=status)


@equipment_bp.route("/deliver", methods=["GET", "POST"])
@login_required
@advisor_required
def deliver():
    if request.method == "GET":
        active_contracts = Contract.query.filter_by(status="active").order_by(Contract.contract_number).all()
        available = Equipment.query.filter_by(status="available").order_by(Equipment.equipment_type, Equipment.serial_number).all()
        suppliers = Supplier.query.order_by(Supplier.name).all()
        return render_template("equipment/deliver.html", contracts=active_contracts, available=available, suppliers=suppliers)
    contract_id = request.form.get("contract_id", type=int)
    supplier_id = request.form.get("supplier_id", type=int)
    equipment_ids = request.form.getlist("equipment_id", type=int)
    if not contract_id or not equipment_ids:
        flash("Select a contract and at least one equipment item.", "danger")
        return redirect(url_for("equipment.deliver"))
    supplier = Supplier.query.get(supplier_id) if supplier_id else None
    contract = Contract.query.get_or_404(contract_id)
    if contract.status != "active":
        flash("Only active contracts can receive equipment.", "danger")
        return redirect(url_for("equipment.deliver"))
    assigned = 0
    for eid in equipment_ids:
        eq = Equipment.query.get(eid)
        if eq and eq.status == "available":
            a = EquipmentAssignment(contract_id=contract_id, equipment_id=eq.id)
            db.session.add(a)
            if supplier:
                d = Delivery(supplier_id=supplier.id, equipment_id=eq.id, contract_id=contract_id)
                db.session.add(d)
            eq.status = "assigned"
            assigned += 1
    db.session.commit()
    flash(f"Delivered {assigned} equipment item(s) to contract {contract.contract_number}.", "success")
    return redirect(url_for("equipment.list_equipment"))
