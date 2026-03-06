"""Client management: create and list clients (Advisor)."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Client, User, Particular, Enterprise
from app.decorators import advisor_required

clients_bp = Blueprint("clients", __name__)

CLIENT_TYPES = ["particular", "enterprise"]


@clients_bp.route("/")
@login_required
@advisor_required
def list_clients():
    q = Client.query.order_by(Client.name)
    client_type = request.args.get("type")
    if client_type and client_type in CLIENT_TYPES:
        q = q.filter_by(client_type=client_type)
    clients = q.all()
    return render_template("clients/list.html", clients=clients, client_type=client_type or "all")


@clients_bp.route("/create", methods=["GET", "POST"])
@login_required
@advisor_required
def create():
    if request.method == "GET":
        return render_template("clients/create.html", client_types=CLIENT_TYPES)
    client_type = request.form.get("client_type")
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    registration_number = request.form.get("registration_number", "").strip()
    create_user_account = request.form.get("create_user_account") == "on"
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    if not client_type or client_type not in CLIENT_TYPES or not name or not email:
        flash("Client type, name, and email are required.", "danger")
        return redirect(url_for("clients.create"))

    if client_type == "particular":
        client = Particular(
            name=name,
            email=email,
            phone=phone or None,
            address=address or None,
        )
    else:
        client = Enterprise(
            name=name,
            email=email,
            phone=phone or None,
            address=address or None,
            registration_number=registration_number or None,
        )
    db.session.add(client)
    db.session.flush()
    if create_user_account and username and password:
        if User.query.filter_by(username=username).first():
            flash("Username already exists. Client created without login.", "warning")
        else:
            u = User(username=username, role="client", client_id=client.id)
            u.set_password(password)
            db.session.add(u)
    db.session.commit()
    flash(f"Client {name} created.", "success")
    return redirect(url_for("clients.list_clients"))
