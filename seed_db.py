"""Seed database with initial advisor, sample clients, equipment (UML-aligned)."""
import sys
from decimal import Decimal
from app import create_app, db
from app.models import (
    User, Particular, Enterprise, Contract, Order, Equipment,
    Supplier, Tax,
)
from datetime import date, timedelta

app = create_app()
with app.app_context():
    advisor = User.query.filter_by(username="advisor").first()
    if advisor:
        advisor.set_password("advisor123")
        db.session.commit()
        client1 = User.query.filter_by(username="client1").first()
        if client1:
            client1.set_password("client123")
            db.session.commit()
        print("Passwords reset. Advisor: username=advisor, password=advisor123. Client: username=client1, password=client123.")
        sys.exit(0)
    # Advisor
    advisor = User(username="advisor", role="advisor")
    advisor.set_password("advisor123")
    db.session.add(advisor)
    # Clients (UML: Particular and Enterprise)
    c1 = Particular(name="Jean Dupont", email="jean.dupont@example.com", phone="514-555-0101", address="123 Rue Saint-Denis, Montreal QC")
    c2 = Enterprise(name="Tech Solutions Inc.", email="billing@techsolutions.ca", registration_number="NEQ 1234567890")
    c3 = Enterprise(name="City of Montreal", email="it@ville.montreal.qc.ca", registration_number="GOV-MTL-001")
    for c in (c1, c2, c3):
        db.session.add(c)
    db.session.flush()
    client_user = User(username="client1", role="client", client_id=c1.id)
    client_user.set_password("client123")
    db.session.add(client_user)
    # Contract + Order (Order inscribes Contract)
    start = date.today()
    end = start + timedelta(days=365)
    contract = Contract(
        client_id=c1.id,
        contract_number="ABN-2026-00001",
        start_date=start,
        end_date=end,
        status="active",
        monthly_fee=Decimal("79.99"),
        annual_fee=Decimal("959.88"),
    )
    db.session.add(contract)
    db.session.flush()
    order = Order(contract_id=contract.id, order_date=start, status="active")
    db.session.add(order)
    # Tax (GST, QST)
    if not Tax.query.filter_by(name="GST").first():
        db.session.add(Tax(name="GST", rate=Decimal("0.05")))
    if not Tax.query.filter_by(name="QST").first():
        db.session.add(Tax(name="QST", rate=Decimal("0.09975")))
    # Supplier (delivers equipment)
    supplier = Supplier(name="ABONNET Supply Co.", contact_email="supply@abonnet.com", contact_phone="514-555-0200")
    db.session.add(supplier)
    db.session.flush()
    # Equipment
    for eq_type, serial, model in [
        ("computer", "PC-MTL-001", "Dell OptiPlex"),
        ("computer", "PC-MTL-002", "Dell OptiPlex"),
        ("modem", "MOD-001", "Cable Modem X"),
        ("modem", "MOD-002", "Cable Modem X"),
    ]:
        db.session.add(Equipment(equipment_type=eq_type, serial_number=serial, model=model, status="available", supplier_id=supplier.id))
    db.session.commit()
    print("Seed done. Advisor: username=advisor, password=advisor123. Client: username=client1, password=client123.")
