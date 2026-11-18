from unittest.mock import patch
from sqlalchemy.exc import OperationalError


def test_health_endpoints(client):
    assert client.get("/").status_code == 200
    assert client.get("/health").json["status"] == "healthy"
    assert client.get("/ready").status_code == 200


def test_openapi_spec_and_swagger_ui(client):
    spec_response = client.get("/openapi.json")
    assert spec_response.status_code == 200
    spec = spec_response.json
    assert spec["openapi"].startswith("3.")
    assert set(spec["paths"]) == {"/", "/health", "/ready", "/employees", "/employees/{id}"}
    assert {"get", "post"}.issubset(spec["paths"]["/employees"])
    assert {"get", "put", "delete"}.issubset(spec["paths"]["/employees/{id}"])
    assert "EmployeeInput" in spec["components"]["schemas"]
    assert "400" in spec["paths"]["/employees"]["post"]["responses"]
    assert "409" in spec["paths"]["/employees"]["post"]["responses"]
    create_body = spec["paths"]["/employees"]["post"]["requestBody"]
    assert create_body["content"]["application/json"]["examples"]["employee"]["value"]["first_name"] == "Ada"
    update_body = spec["paths"]["/employees/{id}"]["put"]["requestBody"]
    assert update_body["content"]["application/json"]["examples"]["employee"]["value"]["designation"] == "Senior Developer"

    docs_response = client.get("/docs", follow_redirects=True)
    assert docs_response.status_code == 200
    assert b"swagger-ui" in docs_response.data.lower()


def test_crud_and_pagination(client, employee_payload):
    response = client.post("/employees", json=employee_payload)
    assert response.status_code == 201
    employee_id = response.json["data"]["id"]
    assert client.get("/employees?per_page=1").json["pagination"]["total"] == 1
    assert client.get(f"/employees/{employee_id}").json["data"]["email"] == "ada@example.com"
    updated = {**employee_payload, "designation": "Principal Developer"}
    assert client.put(f"/employees/{employee_id}", json=updated).json["data"]["designation"] == "Principal Developer"
    assert client.delete(f"/employees/{employee_id}").status_code == 204
    assert client.get(f"/employees/{employee_id}").status_code == 404


def test_validation_and_duplicate_email(client, employee_payload):
    assert client.post("/employees", json={}).status_code == 400
    assert client.post("/employees", json={**employee_payload, "email": "bad"}).status_code == 400
    assert client.post("/employees", json=employee_payload).status_code == 201
    assert client.post("/employees", json={**employee_payload, "first_name": "Grace"}).status_code == 409


def test_not_found_and_pagination_validation(client):
    assert client.get("/employees/123").status_code == 404
    assert client.put("/employees/123", json={}).status_code == 404
    assert client.delete("/employees/123").status_code == 404
    assert client.get("/employees?page=0").status_code == 400


def test_database_failure_returns_safe_response(client):
    with patch("app.routes.db.session.execute", side_effect=OperationalError("select 1", {}, Exception("offline"))):
        response = client.get("/ready")
    assert response.status_code == 503
    assert "offline" not in response.get_data(as_text=True)
