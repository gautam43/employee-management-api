import logging
import os
from flask import Flask, jsonify, redirect
from flask_swagger_ui import get_swaggerui_blueprint
from sqlalchemy.exc import SQLAlchemyError
from .extensions import db
from .routes import api
from .openapi import build_spec


def create_app(test_config=None):
    app = Flask(__name__)
    env = os.getenv("APP_ENV", "development").lower()
    defaults = {
        "development": {"DEBUG": False, "SQLALCHEMY_DATABASE_URI": os.getenv("DATABASE_URL", "")},
        "testing": {"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///testing.db"},
        "production": {"SQLALCHEMY_DATABASE_URI": os.getenv("DATABASE_URL", "")},
    }
    if env not in defaults:
        raise RuntimeError("APP_ENV must be development, testing, or production")
    app.config.update(defaults[env])
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JSON_SORT_KEYS"] = False
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL is required outside testing")
    db.init_app(app)
    app.register_blueprint(api)
    app.extensions["openapi_spec"] = build_spec()

    swagger_ui = get_swaggerui_blueprint(
        "/docs",
        "/openapi.json",
        config={"app_name": "Employee Management API"},
    )
    app.register_blueprint(swagger_ui)

    @app.get("/docs")
    def swagger_docs_root():
        return redirect("/docs/", code=302)

    @app.get("/openapi.json")
    def openapi_json():
        return jsonify(app.extensions["openapi_spec"])

    if not app.config.get("TESTING"):
        with app.app_context():
            db.create_all()

    level = getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO)
    logging.basicConfig(level=level, format='{"timestamp":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","message":"%(message)s"}')
    app.logger.setLevel(level)

    @app.errorhandler(404)
    def route_not_found(_error):
        return jsonify(error={"code": "not_found", "message": "Resource not found"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error("Unhandled request error", exc_info=error)
        return jsonify(error={"code": "internal_error", "message": "An internal error occurred"}), 500

    return app
