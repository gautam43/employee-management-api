"""OpenAPI 3 definition for the existing Flask routes."""

from apispec import APISpec


def build_spec():
    spec = APISpec(
        title="Employee Management API",
        version="1.0.0",
        openapi_version="3.0.3",
        info={
            "description": "Employee directory REST API. Use `/docs` for interactive documentation.",
        },
        servers=[{"url": "/", "description": "Current API host"}],
        tags=[
            {"name": "Service", "description": "Service health and metadata"},
            {"name": "Employees", "description": "Employee directory operations"},
        ],
    )

    spec.components.schema(
        "EmployeeInput",
        {
            "type": "object",
            "required": ["first_name", "last_name", "email", "department", "designation", "salary", "joining_date"],
            "properties": {
                "first_name": {"type": "string", "maxLength": 100, "example": "Ada"},
                "last_name": {"type": "string", "maxLength": 100, "example": "Lovelace"},
                "email": {"type": "string", "format": "email", "maxLength": 254, "example": "ada@example.com"},
                "department": {"type": "string", "maxLength": 100, "example": "Engineering"},
                "designation": {"type": "string", "maxLength": 100, "example": "Developer"},
                "salary": {"type": "number", "format": "double", "minimum": 0, "exclusiveMinimum": True, "maximum": 9999999999.99, "example": 90000},
                "joining_date": {"type": "string", "format": "date", "example": "2024-01-15"},
            },
            "additionalProperties": False,
            "example": {
                "first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com",
                "department": "Engineering", "designation": "Developer", "salary": 90000,
                "joining_date": "2024-01-15",
            },
        },
    )
    spec.components.schema(
        "Employee",
        {
            "type": "object",
            "required": ["id", "first_name", "last_name", "email", "department", "designation", "salary", "joining_date", "created_at", "updated_at"],
            "properties": {
                "id": {"type": "integer", "format": "int64", "example": 1},
                "first_name": {"type": "string"}, "last_name": {"type": "string"},
                "email": {"type": "string", "format": "email"}, "department": {"type": "string"},
                "designation": {"type": "string"}, "salary": {"type": "string", "example": "90000.00"},
                "joining_date": {"type": "string", "format": "date"},
                "created_at": {"type": "string", "format": "date-time"},
                "updated_at": {"type": "string", "format": "date-time"},
            },
        },
    )
    spec.components.schema("EmployeeResponse", {"type": "object", "properties": {"data": {"$ref": "#/components/schemas/Employee"}}})
    spec.components.schema(
        "EmployeeListResponse",
        {"type": "object", "properties": {
            "data": {"type": "array", "items": {"$ref": "#/components/schemas/Employee"}},
            "pagination": {"type": "object", "properties": {
                "page": {"type": "integer"}, "per_page": {"type": "integer"},
                "total": {"type": "integer"}, "pages": {"type": "integer"},
            }},
        }},
    )
    spec.components.schema("Error", {"type": "object", "properties": {"error": {
        "type": "object", "required": ["code", "message"], "properties": {
            "code": {"type": "string", "example": "validation_error"},
            "message": {"type": "string", "example": "Request validation failed"},
            "details": {"type": "object", "additionalProperties": {"type": "string"}},
        },
    }}})

    def json_response(description, schema):
        return {"description": description, "content": {"application/json": {"schema": schema}}}

    error_response = {"$ref": "#/components/schemas/Error"}
    ok = json_response("Successful response", {"type": "object"})
    spec.path(path="/", operations={"get": {
        "tags": ["Service"], "summary": "Get service information", "responses": {"200": ok},
    }})
    spec.path(path="/health", operations={"get": {
        "tags": ["Service"], "summary": "Liveness probe", "description": "Confirms the API process is running; does not check the database.",
        "responses": {"200": json_response("Application is healthy", {"type": "object", "properties": {"status": {"type": "string", "example": "healthy"}}})},
    }})
    spec.path(path="/ready", operations={"get": {
        "tags": ["Service"], "summary": "Readiness probe", "description": "Checks application readiness and database connectivity.",
        "responses": {
            "200": json_response("Application and database are ready", {"type": "object", "properties": {"status": {"type": "string"}, "database": {"type": "string"}}}),
            "503": json_response("Database unavailable", error_response),
        },
    }})
    spec.path(path="/employees", operations={
        "get": {
            "tags": ["Employees"], "summary": "List employees", "description": "Returns an employee page. `per_page` is limited to 100.",
            "parameters": [
                {"name": "page", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 1, "default": 1}},
                {"name": "per_page", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20}},
            ],
            "responses": {
                "200": json_response("Employee page", {"$ref": "#/components/schemas/EmployeeListResponse"}),
                "400": json_response("Invalid pagination parameters", error_response),
                "503": json_response("Employee data unavailable", error_response),
            },
        },
        "post": {
            "tags": ["Employees"], "summary": "Create employee",
            "description": "Creates an employee. Email addresses are stored in lowercase and must be unique.",
            "requestBody": {"required": True, "content": {"application/json": {
                "schema": {"$ref": "#/components/schemas/EmployeeInput"},
                "examples": {"employee": {"summary": "New employee", "value": {
                    "first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com",
                    "department": "Engineering", "designation": "Developer", "salary": 90000,
                    "joining_date": "2024-01-15",
                }}}
            }}},
            "responses": {
                "201": json_response("Employee created", {"$ref": "#/components/schemas/EmployeeResponse"}),
                "400": json_response("Invalid request body or fields", error_response),
                "409": json_response("Email already exists", error_response),
                "503": json_response("Employee data unavailable", error_response),
            },
        },
    })
    employee_parameter = {"name": "id", "in": "path", "required": True, "description": "Employee ID", "schema": {"type": "integer", "format": "int64", "minimum": 1}}
    spec.path(path="/employees/{id}", operations={
        "get": {
            "tags": ["Employees"], "summary": "Get employee", "parameters": [employee_parameter],
            "responses": {
                "200": json_response("Employee found", {"$ref": "#/components/schemas/EmployeeResponse"}),
                "404": json_response("Employee not found", error_response),
                "503": json_response("Employee data unavailable", error_response),
            },
        },
        "put": {
            "tags": ["Employees"], "summary": "Replace employee", "description": "Replaces all employee fields; all seven business fields are required.",
            "parameters": [employee_parameter],
            "requestBody": {"required": True, "content": {"application/json": {
                "schema": {"$ref": "#/components/schemas/EmployeeInput"},
                "examples": {"employee": {"summary": "Updated employee", "value": {
                    "first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com",
                    "department": "Engineering", "designation": "Senior Developer", "salary": 105000,
                    "joining_date": "2024-01-15",
                }}}
            }}},
            "responses": {
                "200": json_response("Employee updated", {"$ref": "#/components/schemas/EmployeeResponse"}),
                "400": json_response("Invalid request body or fields", error_response),
                "404": json_response("Employee not found", error_response),
                "409": json_response("Email already exists", error_response),
                "503": json_response("Employee data unavailable", error_response),
            },
        },
        "delete": {
            "tags": ["Employees"], "summary": "Delete employee", "parameters": [employee_parameter],
            "responses": {
                "204": {"description": "Employee deleted"},
                "404": json_response("Employee not found", error_response),
                "503": json_response("Employee data unavailable", error_response),
            },
        },
    })
    return spec.to_dict()
