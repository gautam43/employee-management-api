import re
from datetime import date
from decimal import Decimal, InvalidOperation
from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from .extensions import db
from .models import Employee

api = Blueprint("api", __name__)
FIELDS = ("first_name", "last_name", "email", "department", "designation", "salary", "joining_date")
EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def error(code, message, status, details=None):
    body = {"error": {"code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    return jsonify(body), status


def validate(payload, partial=False):
    if not isinstance(payload, dict):
        return None, {"body": "A JSON object is required"}
    errors, values = {}, {}
    if not partial:
        for field in FIELDS:
            if field not in payload:
                errors[field] = "This field is required"
    unknown = set(payload) - set(FIELDS)
    for field in unknown:
        errors[field] = "Unknown field"
    for field in FIELDS:
        if field not in payload:
            continue
        value = payload[field]
        if field in ("first_name", "last_name", "department", "designation", "email"):
            if not isinstance(value, str) or not value.strip():
                errors[field] = "Must be a non-empty string"
            elif len(value.strip()) > (254 if field == "email" else 100):
                errors[field] = "Value is too long"
            else:
                value = value.strip()
                if field == "email":
                    value = value.lower()
                    if not EMAIL.match(value):
                        errors[field] = "Must be a valid email address"
                values[field] = value
        elif field == "salary":
            try:
                amount = Decimal(str(value))
                if not amount.is_finite() or amount <= 0 or amount > Decimal("9999999999.99"):
                    raise InvalidOperation
                values[field] = amount.quantize(Decimal("0.01"))
            except (InvalidOperation, ValueError, TypeError):
                errors[field] = "Must be a positive amount with at most 10 integer digits"
        elif field == "joining_date":
            try:
                if not isinstance(value, str):
                    raise ValueError
                values[field] = date.fromisoformat(value)
            except ValueError:
                errors[field] = "Must be an ISO date (YYYY-MM-DD)"
    return (values if not errors else None), errors


@api.get("/")
def index():
    return jsonify(service="Employee Management API", status="ok", version="1.0.0")


@api.get("/health")
def health():
    return jsonify(status="healthy"), 200


@api.get("/ready")
def ready():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify(status="ready", database="available"), 200
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Readiness database check failed")
        return error("service_unavailable", "Database is unavailable", 503)


@api.get("/employees")
def list_employees():
    try:
        page, per_page = request.args.get("page", "1"), request.args.get("per_page", "20")
        if not page.isdigit() or not per_page.isdigit() or int(page) < 1 or not 1 <= int(per_page) <= 100:
            return error("validation_error", "Invalid pagination parameters", 400,
                         {"page": "Must be a positive integer", "per_page": "Must be between 1 and 100"})
        pagination = db.paginate(db.select(Employee).order_by(Employee.id), page=int(page), per_page=int(per_page), error_out=False)
        return jsonify(data=[e.to_dict() for e in pagination.items], pagination={"page": pagination.page, "per_page": pagination.per_page, "total": pagination.total, "pages": pagination.pages}), 200
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Employee list query failed")
        return error("service_unavailable", "Employee data is temporarily unavailable", 503)


@api.get("/employees/<int:employee_id>")
def get_employee(employee_id):
    try:
        employee = db.session.get(Employee, employee_id)
        return (jsonify(data=employee.to_dict()), 200) if employee else error("not_found", "Employee not found", 404)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Employee lookup failed")
        return error("service_unavailable", "Employee data is temporarily unavailable", 503)


@api.post("/employees")
def create_employee():
    values, problems = validate(request.get_json(silent=True))
    if problems:
        return error("validation_error", "Request validation failed", 400, problems)
    try:
        if db.session.scalar(db.select(Employee.id).where(Employee.email == values["email"])):
            return error("duplicate_email", "An employee with this email already exists", 409, {"email": "Already in use"})
        employee = Employee(**values)
        db.session.add(employee)
        db.session.commit()
        return jsonify(data=employee.to_dict()), 201
    except IntegrityError:
        db.session.rollback()
        return error("duplicate_email", "An employee with this email already exists", 409, {"email": "Already in use"})
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Employee create failed")
        return error("service_unavailable", "Employee data is temporarily unavailable", 503)


@api.put("/employees/<int:employee_id>")
def update_employee(employee_id):
    try:
        employee = db.session.get(Employee, employee_id)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Employee lookup failed")
        return error("service_unavailable", "Employee data is temporarily unavailable", 503)
    if not employee:
        return error("not_found", "Employee not found", 404)
    values, problems = validate(request.get_json(silent=True))
    if problems:
        return error("validation_error", "Request validation failed", 400, problems)
    try:
        duplicate = db.session.scalar(db.select(Employee.id).where(Employee.email == values["email"], Employee.id != employee_id))
        if duplicate:
            return error("duplicate_email", "An employee with this email already exists", 409, {"email": "Already in use"})
        for key, value in values.items():
            setattr(employee, key, value)
        db.session.commit()
        return jsonify(data=employee.to_dict()), 200
    except IntegrityError:
        db.session.rollback()
        return error("duplicate_email", "An employee with this email already exists", 409, {"email": "Already in use"})
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Employee update failed")
        return error("service_unavailable", "Employee data is temporarily unavailable", 503)


@api.delete("/employees/<int:employee_id>")
def delete_employee(employee_id):
    try:
        employee = db.session.get(Employee, employee_id)
        if not employee:
            return error("not_found", "Employee not found", 404)
        db.session.delete(employee)
        db.session.commit()
        return "", 204
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Employee delete failed")
        return error("service_unavailable", "Employee data is temporarily unavailable", 503)
