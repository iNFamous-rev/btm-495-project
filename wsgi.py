"""Production WSGI entry point for ABONNET ISMS."""
import os
from app import create_app

# Use FLASK_CONFIG env for config class path, or default Config
config_class = os.environ.get("FLASK_CONFIG") or "config.Config"
application = create_app(config_class)
