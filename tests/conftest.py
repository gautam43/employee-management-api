import pytest
from app import create_app
from app.extensions import db


@pytest.fixture
def app(tmp_path):
    database = tmp_path / "test.sqlite"
    application = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database}"})
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def employee_payload():
    return {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com", "department": "Engineering", "designation": "Developer", "salary": 90000, "joining_date": "2024-01-15"}
