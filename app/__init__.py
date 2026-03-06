"""Flask application factory for ABONNET ISMS."""
import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()

# Templates live in project root /templates (sibling to app/)
_here = os.path.dirname(os.path.abspath(__file__))
_template_folder = os.path.join(os.path.dirname(_here), "templates")


def create_app(config_class="config.Config"):
    flask_app = Flask(__name__, template_folder=_template_folder)
    flask_app.config.from_object(config_class)
    db.init_app(flask_app)
    login_manager.init_app(flask_app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from app.auth import auth_bp
    from app.main import main_bp
    from app.contracts import contracts_bp
    from app.clients import clients_bp
    from app.equipment import equipment_bp
    from app.invoices import invoices_bp
    from app.reports import reports_bp

    flask_app.register_blueprint(auth_bp, url_prefix="/auth")
    flask_app.register_blueprint(main_bp)
    flask_app.register_blueprint(contracts_bp, url_prefix="/contracts")
    flask_app.register_blueprint(clients_bp, url_prefix="/clients")
    flask_app.register_blueprint(equipment_bp, url_prefix="/equipment")
    flask_app.register_blueprint(invoices_bp, url_prefix="/invoices")
    flask_app.register_blueprint(reports_bp, url_prefix="/reports")

    with flask_app.app_context():
        import app.models  # noqa: F401
        db.create_all()

    return flask_app
