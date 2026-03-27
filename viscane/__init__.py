import os

from flask import Flask

from .admin_routes import register_admin_routes
from .auth_routes import register_auth_routes
from .database_setup import initialize_database
from .extensions import db
from .portal_routes import register_portal_routes

DEFAULT_PORT = int(os.getenv("PORT", "5001"))


def create_app():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config["SECRET_KEY"] = os.getenv("VISCANE_SECRET_KEY", "change-this-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///viscane.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    initialize_database(app)
    register_portal_routes(app)
    register_auth_routes(app)
    register_admin_routes(app)
    return app
