# Employee Management API — End-to-End DevOps & Azure CI/CD Project

> A hands-on Flask REST API project exploring Docker, Azure DevOps CI/CD, PostgreSQL, database migrations, Azure Container Apps, and deployment governance.

---

## Project Overview

This repository is a practical DevOps learning project built around an Employee Management REST API. The project evolves from a local Docker Compose setup into an Azure-hosted application, with CI/CD implemented through Azure DevOps.

**What this project demonstrates**
- Flask REST API development and containerization
- Local development with Docker Compose and PostgreSQL
- Automated testing with Pytest
- Azure DevOps pipelines and self-hosted agents
- Docker image build and push to Azure Container Registry (ACR)
- Azure Database for PostgreSQL Flexible Server
- Flask-Migrate / Alembic database migrations
- Azure Container Apps and Container Apps Jobs
- Managed identity and Azure Key Vault integration
- Pipeline environments, approvals, checks, and branch policies

> **Learning scope:** The Dev deployment is implemented against Azure infrastructure. Stage and Production deployment stages demonstrate pipeline governance and are simulated; additional Stage/Production infrastructure is not provisioned as part of this project.

## Project Video Series

| Part | Topics |
|---|---|
| **Part 1** | Local application, Docker, Docker Compose, and the initial Azure DevOps pipeline |
| **Part 2** | Self-hosted Azure DevOps agent, addressing dependency-installation timeout issues, Docker build, and pushing to ACR |
| **Part 3** | Database migration concepts, Azure infrastructure, PostgreSQL, Azure Container Apps, Container Apps Job, and completing the Dev deployment |
| **Part 4** | Multi-environment pipeline concepts, branch policies, approvals and checks, and deployment governance |

## Branches and Pipeline Scope

### `master` — Demo pipeline through ACR (Parts 1–2)

The `master` branch represents the earlier pipeline demonstration:
- Local Docker and Docker Compose workflow
- Azure DevOps CI pipeline
- Self-hosted agent setup and usage
- Docker image build
- Image push to Azure Container Registry (ACR)

This branch is the demonstration pipeline that progresses through the ACR push milestone.

### `feature/azure-container-apps` — Complete Dev deployment (Parts 3–4)

This branch contains the extended implementation for the complete Dev deployment:
- Database migration scripts and migration configuration
- PostgreSQL setup in Azure
- Azure Container Apps infrastructure
- Azure Container Apps Job for migrations
- Key Vault integration
- Managed identity configuration
- Azure DevOps migration and deployment stages
- Dev deployment to Azure Container Apps
- Pipeline enhancements for Stage/Prod governance demonstrations

The full Dev implementation—including the migration folder and Azure deployment configuration—is developed on this branch.

---

## Architecture

### Local development

```mermaid
flowchart TD
    Client["Client / Swagger / curl"] --> API["Flask API"]
    API --> DB["PostgreSQL"]
    API --> Docs["Swagger UI / OpenAPI"]
```

Docker Compose runs the API and PostgreSQL locally. PostgreSQL data is persisted in a named volume.

### CI/CD and Azure Dev deployment

```mermaid
flowchart TD
    A["Git branch / commit"] --> B["Azure DevOps Pipeline"]
    B --> C["Build and Test"]
    C --> D["Build Docker Image"]
    D --> E["Push to ACR"]
    E --> F["Database Migration Job"]
    F --> G["Deploy API to Azure Container Apps"]
    G --> H["Dev"]
```

### Azure infrastructure

```mermaid
flowchart TD
    ADO["Azure DevOps Self-Hosted Agent"] --> ACR["Azure Container Registry"]
    ACR --> API["Azure Container Apps: Employee API"]
    ACR --> JOB["Azure Container Apps Job: DB Migration"]
    API --> KV["Azure Key Vault"]
    JOB --> KV
    API --> PG["Azure PostgreSQL Flexible Server"]
    JOB --> PG
```

The API and migration Job use managed identity-based access where configured. The database connection string is stored in Azure Key Vault rather than committed to source control.

## Application Architecture

The application follows a Flask application-factory structure:
- `app/__init__.py` creates the Flask app and selects configuration using `APP_ENV`.
- `app/routes.py` implements the HTTP contract.
- `app/models.py` defines the SQLAlchemy model(s).
- `app/extensions.py` owns shared SQLAlchemy extensions.
- `wsgi.py` exposes the application to Gunicorn.

PostgreSQL is the normal runtime database. Tests use an isolated SQLite database.

Database schema changes are managed through Flask-Migrate and committed Alembic migration scripts. Application startup does **not** automatically create or modify database tables.

See `DATABASE_MIGRATIONS.md` for the migration developer workflow.

## Prerequisites

- Python 3.12 and pip
- Docker Engine or Docker Desktop with Docker Compose
- PostgreSQL 14+ if running the application outside Compose
- Azure CLI
- Azure DevOps organization and project
- Azure subscription with permission to create and configure the Azure resources used in this project
- Azure DevOps self-hosted agent

## Local Setup

### Create a Python virtual environment

**PowerShell:**
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**Linux/macOS:**
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Configure and run the application outside Compose

**PowerShell:**
```powershell
$env:APP_ENV = "development"
$env:DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@localhost:5432/employees"
$env:PORT = "8000"
$env:LOG_LEVEL = "INFO"
flask --app wsgi:app run --host 0.0.0.0 --port $env:PORT
```

**Linux/macOS:**
```bash
export APP_ENV=development
export DATABASE_URL='postgresql+psycopg://USER:PASSWORD@localhost:5432/employees'
export PORT=8000
export LOG_LEVEL=INFO
flask --app wsgi:app run --host 0.0.0.0 --port "$PORT"
```

Development and production require `DATABASE_URL`. Testing uses `APP_ENV=testing` and the separate `sqlite:///testing.db` configuration.

## Environment Variables

| Variable | Purpose | Default / notes |
|---|---|---|
| `APP_ENV` | Selects `development`, `testing`, or `production` configuration | `development` |
| `DATABASE_URL` | SQLAlchemy database connection string | Required for development and production; use `postgresql+psycopg://...` |
| `PORT` | HTTP listener port | `8000` in container |
| `LOG_LEVEL` | Python logging level | `INFO` |
| `POSTGRES_DB` | Compose database name | `employees` |
| `POSTGRES_USER` | Compose database user | `employee` |
| `POSTGRES_PASSWORD` | Compose database password | Set in `.env`; never commit it |

Create the Compose environment file:

```powershell
Copy-Item .env.example .env
```

On macOS/Linux:
```bash
cp .env.example .env
```

Edit `.env` and use a unique password. `.env` is ignored by Git. Never commit credentials; use a secret store for deployed environments.

## Docker

### Build
```bash
docker build -t employee-management-api:local .
```

### Run
The container must be able to reach the PostgreSQL instance referenced by `DATABASE_URL`.

```bash
docker run --rm -p 8000:8000 \
  -e APP_ENV=production \
  -e DATABASE_URL="$DATABASE_URL" \
  -e PORT=8000 \
  employee-management-api:local
```

The image uses a multi-stage build, a non-root `app` user, Gunicorn, and a `/health` Docker health check.

## Docker Compose

**PowerShell:**
```powershell
Copy-Item .env.example .env
# Edit .env and set a unique POSTGRES_PASSWORD
docker compose up --build
```

**macOS/Linux:**
```bash
cp .env.example .env
# Edit .env and set a unique POSTGRES_PASSWORD
docker compose up --build
```

PostgreSQL data persists in the `postgres_data` named volume.

Stop the services:
```bash
docker compose down
```

> **Warning:** `docker compose down -v` removes the named database volume and its data.

## API Documentation

- Swagger UI: http://localhost:8000/docs
- OpenAPI JSON: http://localhost:8000/openapi.json

### Routes

| Method | Path | Result |
|---|---|---|
| `GET` | `/` | Service information |
| `GET` | `/health` | Liveness probe; does not require the database |
| `GET` | `/ready` | Readiness probe, including `SELECT 1` |
| `GET` | `/docs` | Interactive Swagger UI |
| `GET` | `/openapi.json` | OpenAPI 3 specification |
| `GET` | `/employees?page=1&per_page=20` | Paginated employee list |
| `GET` | `/employees/{id}` | Retrieve one employee |
| `POST` | `/employees` | Create employee (`201`) |
| `PUT` | `/employees/{id}` | Replace employee fields |
| `DELETE` | `/employees/{id}` | Delete employee (`204`) |

### API contract and validation

- Errors use the shape `{"error":{"code":"...","message":"...","details":{...}}}`.
- Employee creation and updates require all seven business fields.
- Dates use `YYYY-MM-DD`.
- Salary must be positive.
- Email comparison is case-insensitive.
- Pagination defaults to page 1 and 20 rows, with a maximum of 100 rows per page.

### curl examples

```bash
curl -i http://localhost:8000/health
curl -i http://localhost:8000/ready
curl -i 'http://localhost:8000/employees?page=1&per_page=20'

curl -i -X POST http://localhost:8000/employees \
  -H 'Content-Type: application/json' \
  -d '{"first_name":"Ada","last_name":"Lovelace","email":"ada@example.com","department":"Engineering","designation":"Developer","salary":90000,"joining_date":"2024-01-15"}'

curl -i http://localhost:8000/employees/1

curl -i -X PUT http://localhost:8000/employees/1 \
  -H 'Content-Type: application/json' \
  -d '{"first_name":"Ada","last_name":"Lovelace","email":"ada@example.com","department":"Engineering","designation":"Senior Developer","salary":105000,"joining_date":"2024-01-15"}'

curl -i -X DELETE http://localhost:8000/employees/1
```

Successful creation returns `201` and a `data` object. Timestamps in a real response reflect when the row was created or updated.

## Tests

```bash
python -m pip install -r requirements.txt
pytest
```

Tests use an isolated database under Pytest's temporary directory. They cover probes, CRUD, pagination, validation, duplicate email, not-found responses, and safe handling of a database failure.

---

# Azure Implementation — Dev

The Azure implementation uses Azure Container Registry, Azure Container Apps, Azure Container Apps Jobs, PostgreSQL Flexible Server, Azure Key Vault, and managed identity.

> Review resource names, region, subscription, network access, pricing, and permissions before running commands. Never put passwords or secret values in shell history or source control.

## Azure resource inventory

| Resource | Value |
|---|---|
| Resource group | `rg-emp-test` |
| Region for main app resources | `centralindia` |
| Azure Container Registry | `acremployeedevopstest2` |
| ACR login server | `acremployeedevopstest2.azurecr.io` |
| Image repository | `employee-management-api` |
| PostgreSQL database | `employee_db` |
| PostgreSQL application user | `employee_app_user` |
| Key Vault | `kvemployeedevopstest2` |
| Key Vault secret name | `dev-database-url` |
| Container Apps Environment | `managedEnvironment-rgemptest-9add` |
| Container App | `azure-emp-container-app` |
| Migration Job | `employee-db-migration-dev` |
| Migration identity | `employee-migration-identity` |
| Azure DevOps service connection | `sc-azure-employee-devops-test` |
| Self-hosted agent pool | `ado-emp-agent` |
| Ingress target port | `8000` |
| Example image tag | Build ID (e.g. `36`) |

The PostgreSQL Flexible Server was provisioned in South Central India in the learning setup. Main app/container resources were provisioned in Central India. Confirm resource locations before making changes.

## Azure CLI — Login and Select Subscription

```bash
az login
az account list -o table
az account set --subscription "041c2532-e333-469c-818b-8572459f054f"
az account show -o table
```

## Resource Group

```bash
az group create \
  --name rg-emp-test \
  --location centralindia
```

## Azure Container Registry

### Create ACR
```bash
az acr create \
  --resource-group rg-emp-test \
  --name acremployeedevopstest2 \
  --location centralindia \
  --sku Basic
```

### Login
```bash
az acr login --name acremployeedevopstest2
```

### Build and push an image (CLI example)
```bash
docker build -t employee-management-api:local .
docker tag employee-management-api:local \
  acremployeedevopstest2.azurecr.io/employee-management-api:local
docker push acremployeedevopstest2.azurecr.io/employee-management-api:local
```

In the Azure DevOps pipeline, the image tag is based on the build ID.

### Inspect repositories and tags
```bash
az acr repository list --name acremployeedevopstest2 -o table

az acr repository show-tags \
  --name acremployeedevopstest2 \
  --repository employee-management-api \
  -o table
```

## Azure Database for PostgreSQL Flexible Server

The deployed application uses Azure Database for PostgreSQL Flexible Server.

- Database: `employee_db`
- Application user: `employee_app_user`
- Connection string: stored in Key Vault
- TLS/SSL: `sslmode=require`

### Configuration principles

1. Provision the PostgreSQL Flexible Server.
2. Configure networking deliberately. The learning setup used public connectivity and firewall configuration; this is not a recommendation to leave broad access enabled in production.
3. Create the application database.
4. Create/configure the application database user and grant required permissions.
5. Test connectivity.
6. Store the database connection string in Key Vault.

Server names, administrator credentials, IP addresses, and exact server-creation command are environment-specific and intentionally not embedded here.

### Provision the database and application user from Azure Cloud Shell

These commands illustrate the database setup performed through `psql` in Azure Cloud Shell. First, ensure the PostgreSQL Flexible Server networking rules allow the Cloud Shell connection path you are using. Do not broadly open access unless needed, and remove temporary access afterward.

#### 1. Connect to the server

From Azure Cloud Shell (Bash), connect to the built-in `postgres` database using the server administrator account:

```bash
psql "host=<POSTGRES_SERVER>.postgres.database.azure.com port=5432 dbname=postgres user=<POSTGRES_ADMIN_USER> sslmode=require"
```

Replace the placeholders with the server hostname and administrator username for your server. If authentication prompts for a password, enter it securely; do not put it in a script or commit it.

#### 2. Create the application database

At the `psql` prompt:

```sql
CREATE DATABASE employee_db;
```

#### 3. Create the application login

```sql
CREATE USER employee_app_user WITH PASSWORD 'REPLACE_WITH_A_STRONG_PASSWORD';
```

Use a strong, unique password. This example is illustrative; avoid storing the password in shell history, source control, pipeline logs, or documentation.

#### 4. Grant database-level access

```sql
GRANT ALL PRIVILEGES ON DATABASE employee_db TO employee_app_user;
```

#### 5. Connect to the application database and grant schema permissions

```sql
\\c employee_db

GRANT USAGE, CREATE ON SCHEMA public TO employee_app_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO employee_app_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO employee_app_user;
```

The table and sequence grants cover existing objects. If objects are later created by a different database role, configure appropriate default privileges for that role as well; default privileges are creator-specific.

#### 6. Verify the database and role

From `psql`:

```sql
\\l
\\du
\\dn
```

These list databases, roles, and schemas respectively. Exit `psql` with:

```sql
\\q
```

#### 7. Use the application connection string

The application connection string follows this general format (use the actual credentials and server details, and URL-encode special characters in the password where necessary):

```text
postgresql+psycopg://employee_app_user:<PASSWORD>@<POSTGRES_SERVER>.postgres.database.azure.com:5432/employee_db?sslmode=require
```

For this project, the full connection string was stored in Azure Key Vault as `dev-database-url` and referenced by the Azure Container App and migration Job. Do not commit a real connection string.

### Example connection-string format

```text
postgresql+psycopg://USER:PASSWORD@SERVER_NAME:5432/employee_db?sslmode=require
```

## Database Migrations — Flask-Migrate / Alembic

Migrations version schema changes and apply them in a controlled manner as application code evolves.

### Why migrations?

- Version schema changes with application code.
- Apply incremental schema updates.
- Track the database's current migration revision.
- Avoid relying on application startup to create or modify tables.
- Integrate schema updates into CI/CD.

See `DATABASE_MIGRATIONS.md` for the repository-specific workflow.

Common Flask-Migrate commands:

```bash
flask --app app db current
flask --app app db history
flask --app app db upgrade
```

When generating a migration after a model change:

```bash
flask --app app db migrate -m "Describe schema change"
```

Review generated migration scripts before committing them.

### Migration Job in Azure Container Apps

The migration Job runs the migration command independently of the API container.

Its configuration includes:
- Image from Azure Container Registry
- Command: `flask`
- Arguments: `db upgrade`
- `FLASK_APP=app`
- `DATABASE_URL` supplied from a Key Vault-backed secret
- Managed identity for Azure resource access

The Job is manually triggerable during troubleshooting and is integrated into the CI/CD workflow.

## Azure Key Vault

| Setting | Value |
|---|---|
| Vault | `kvemployeedevopstest2` |
| Secret name | `dev-database-url` |
| Secret content | Full PostgreSQL connection string |
| Authorization model | Azure RBAC |

Security principles:
- Do not commit connection strings or credentials.
- Do not print secret values in pipeline logs.
- Use Key Vault references for container environment variables.
- Grant only the required access to managed identities.
- Rotate credentials according to operational requirements.

The API Container App uses a system-assigned managed identity. The migration Job uses the dedicated user-assigned identity `employee-migration-identity`.

## Managed Identity and Role Assignments

The migration identity used in the learning setup:
- User-assigned identity: `employee-migration-identity`
- Resource group: `rg-emp-test`
- ACR permission: `AcrPull`
- Key Vault permission: `Key Vault Secrets User`

### Identify resource IDs

```bash
ACR_ID=$(az acr show \
  --name acremployeedevopstest2 \
  --resource-group rg-emp-test \
  --query id -o tsv)

KV_ID=$(az keyvault show \
  --name kvemployeedevopstest2 \
  --resource-group rg-emp-test \
  --query id -o tsv)

IDENTITY_ID=$(az identity show \
  --name employee-migration-identity \
  --resource-group rg-emp-test \
  --query id -o tsv)

PRINCIPAL_ID=$(az identity show \
  --name employee-migration-identity \
  --resource-group rg-emp-test \
  --query principalId -o tsv)
```

### Assign ACR pull access

The registry uses legacy registry permissions in this setup.

```bash
export MSYS_NO_PATHCONV=1

az role assignment create \
  --assignee-object-id "$PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull \
  --scope "$ACR_ID"
```

### Assign Key Vault secret access

```bash
az role assignment create \
  --assignee-object-id "$PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "Key Vault Secrets User" \
  --scope "$KV_ID"
```

Role assignment propagation can take time. Verify the identity is attached to the intended resource and that roles are assigned at the correct scope.

## Azure Container Apps Environment

The shared Container Apps Environment:

```text
managedEnvironment-rgemptest-9add
```

Inspect environments:

```bash
az containerapp env list -g rg-emp-test -o table

az containerapp env show \
  -n managedEnvironment-rgemptest-9add \
  -g rg-emp-test \
  -o yaml
```

The API Container App and migration Job use this shared environment.

## Azure Container App — Employee API

| Setting | Value |
|---|---|
| App name | `azure-emp-container-app` |
| Resource group | `rg-emp-test` |
| Container Apps Environment | `managedEnvironment-rgemptest-9add` |
| Image | `acremployeedevopstest2.azurecr.io/employee-management-api:<BUILD_ID>` |
| Ingress | External |
| Target port | `8000` |
| `APP_ENV` | `production` |
| `PORT` | `8000` |
| `LOG_LEVEL` | `INFO` |
| Database URL | Key Vault-backed secret reference |
| Identity | System-assigned managed identity |

### Inspect the Container App
```bash
az containerapp list -g rg-emp-test -o table

az containerapp show \
  -n azure-emp-container-app \
  -g rg-emp-test \
  -o yaml
```

### Set ingress target port
The application listens on port `8000` inside the container. Container Apps ingress must target the application listener.

```bash
az containerapp ingress update \
  --name azure-emp-container-app \
  --resource-group rg-emp-test \
  --target-port 8000
```

### Inspect ingress
```bash
az containerapp ingress show \
  --name azure-emp-container-app \
  --resource-group rg-emp-test \
  -o yaml
```

### Update the image (CLI example)
```bash
az containerapp update \
  --name azure-emp-container-app \
  --resource-group rg-emp-test \
  --image acremployeedevopstest2.azurecr.io/employee-management-api:BUILD_ID
```

Replace `BUILD_ID` with the actual image tag.

## Azure Container Apps Job — Database Migration

| Setting | Value |
|---|---|
| Job name | `employee-db-migration-dev` |
| Resource group | `rg-emp-test` |
| Container Apps Environment | `managedEnvironment-rgemptest-9add` |
| Image | Same project image/tag as the deployment |
| Command | `flask` |
| Arguments | `db upgrade` |
| `FLASK_APP` | `app` |
| `DATABASE_URL` | Key Vault-backed Job secret |
| Identity | `employee-migration-identity` |

### Inspect the Job
```bash
az containerapp job list -g rg-emp-test -o table

az containerapp job show \
  -n employee-db-migration-dev \
  -g rg-emp-test \
  -o yaml
```

## Azure DevOps Pipeline

The pipeline implements the following CI/CD flow:

1. Build and test the application.
2. Build the Docker image.
3. Push the image to ACR.
4. Update the migration Job image.
5. Execute the migration Job.
6. Deploy the API image to Azure Container Apps.

### Pipeline variables

```yaml
variables:
  resourceGroup: 'rg-emp-test'
  containerAppName: 'azure-emp-container-app'
  migrationJobName: 'employee-db-migration-dev'
  pythonVersion: '3.12'
  acrName: 'acremployeedevopstest2'
  acrLoginServer: 'acremployeedevopstest2.azurecr.io'
  imageRepository: 'employee-management-api'
  imageTag: '$(Build.BuildId)'
  azureServiceConnection: 'sc-azure-employee-devops-test'
```

### Azure DevOps service connection

```text
sc-azure-employee-devops-test
```

The pipeline uses this service connection for authenticated Azure CLI operations.

### Self-hosted agent

The self-hosted agent pool:

```text
ado-emp-agent
```

The agent was configured on an Ubuntu VM and used for pipeline tasks including Python dependency installation, testing, Docker image build, and image push.

The self-hosted agent approach was introduced during troubleshooting of Python dependency-installation timeout issues encountered during pipeline execution.

## Pipeline Flow — Dev

```mermaid
flowchart TD
    A["Trigger / Commit"] --> B["BuildAndTest"]
    B --> C["BuildAndPush"]
    C --> D["DatabaseMigration"]
    D --> E["DeployDev"]
    E --> F["Azure Container Apps"]
```

| Stage | Responsibility |
|---|---|
| `BuildAndTest` | Install dependencies and run tests |
| `BuildAndPush` | Build and push the image to ACR |
| `DatabaseMigration` | Update and execute the migration Job |
| `DeployDev` | Update the API Container App image |

The image tag uses `$(Build.BuildId)` so the image built in the pipeline can be referenced in subsequent stages.

## Multi-Environment Pipeline Governance — Part 4

Part 4 enhances the pipeline with Dev, Stage, and Prod deployment stages and governance concepts.

### Dev
- Real deployment to the existing Azure Container App.
- Pipeline-driven migration and application deployment.

### Stage
- Demonstrates a Stage environment and deployment job.
- Environment approval/check concepts are explored.
- Deployment actions are simulated; no additional Stage infrastructure is provisioned.

### Prod
- Demonstrates a Prod environment and deployment job.
- Approval and deployment governance concepts are explored.
- Deployment actions are simulated; no additional Production infrastructure is provisioned.

### Branch policies vs environment approvals

| Control | Protects | Example |
|---|---|---|
| Branch policies | Source code and merge process | Reviewer approval, build validation, comment resolution |
| Environment approvals and checks | Deployment progression | Manual approval before Stage or Prod deployment |

Branch policies are configured on repository branches. Environment approvals and checks are configured on Azure DevOps Environments. These are distinct controls that work together.

### Deployment strategies

- `runOnce`: straightforward deployment job execution, used as the primary learning approach.
- `rolling`: progressively deploys across supported deployment targets, such as applicable VM targets.
- `canary`: progressively introduces a deployment on supported target types.

Azure Container Apps revision and traffic management are native Container Apps capabilities; Azure DevOps deployment strategy keywords do not automatically configure ACA traffic percentages.

## Azure DevOps Environment Setup

Create environments from **Pipelines → Environments**:
- `Dev`
- `Stage`
- `Prod`

Deployment jobs reference an Azure DevOps Environment through the YAML `environment` property. Environment-level approvals and checks are configured through the Azure DevOps UI, rather than being defined solely in YAML.

Stage and Prod approval/check behavior is demonstrated while deployment steps are simulated.

## Branch Policies — `master`

Configure policies from **Repos → Branches → `master` → Branch policies**.

Examples explored:
- Minimum reviewers
- Build validation
- Require comments to be resolved
- Restrict bypass permissions
- Configure permitted merge types as appropriate

Branch policies govern whether changes can be merged into the protected branch. Pipeline conditions alone are not a replacement for repository branch policies.

## Azure DevOps Pipeline Conditions

Conditions can control whether a stage, job, or step executes.

| Condition | Meaning |
|---|---|
| `succeeded()` | Previous dependencies succeeded |
| `failed()` | Previous dependencies failed |
| `succeededOrFailed()` | Runs after success or failure, unless canceled |
| `always()` | Runs regardless of prior result, including cancellation scenarios |
| `canceled()` | Previous execution was canceled |

Custom conditions can combine functions such as `and`, `or`, `not`, `eq`, `ne`, `in`, and `startsWith`.

### Example: run only after success on `master`

```yaml
condition: and(
  succeeded(),
  eq(variables['Build.SourceBranch'], 'refs/heads/master')
)
```

### Example: feature branch condition

```yaml
condition: and(
  succeeded(),
  startsWith(variables['Build.SourceBranch'], 'refs/heads/feature/')
)
```

When using custom conditions, include `succeeded()` where the intent is to preserve the normal dependency-success requirement.

## Troubleshooting

### Compose rejects missing variables
Create `.env` from `.env.example` and set `POSTGRES_PASSWORD`.

### API reports not ready
```bash
docker compose ps
docker compose logs db api
```

Compose waits for PostgreSQL's health check before starting the API.

### Port already in use
Set `PORT` in `.env` to another host port, such as `8080`; the container still listens on `8000`.

### Connection refused locally
Ensure PostgreSQL is running, the database exists, and `DATABASE_URL` uses the `postgresql+psycopg` driver prefix.

### Data disappeared
The named volume persists across `docker compose down`. `docker compose down -v` removes it.

### Azure Container Apps returns a gateway timeout

Check that:
- The application process is running.
- Gunicorn listens on `0.0.0.0`.
- The application listener is on port `8000`.
- Container Apps ingress `targetPort` is set to `8000`.
- The active revision is the intended image.
- Traffic is routed to the intended revision.
- Container logs show successful Gunicorn startup.

Inspect the app and ingress:

```bash
az containerapp show \
  --name azure-emp-container-app \
  --resource-group rg-emp-test \
  -o yaml

az containerapp ingress show \
  --name azure-emp-container-app \
  --resource-group rg-emp-test \
  -o yaml
```

### Inspect revisions and traffic

```bash
az containerapp revision list \
  --name azure-emp-container-app \
  --resource-group rg-emp-test \
  -o table

az containerapp ingress traffic show \
  --name azure-emp-container-app \
  --resource-group rg-emp-test \
  -o yaml
```

### Inspect Job

```bash
az containerapp job list -g rg-emp-test -o table

az containerapp job show \
  -n employee-db-migration-dev \
  -g rg-emp-test \
  -o yaml
```

### Inspect ACR

```bash
az acr repository list --name acremployeedevopstest2 -o table

az acr repository show-tags \
  --name acremployeedevopstest2 \
  --repository employee-management-api \
  -o table
```

## Log Analytics

Container Apps logs can be queried through the environment's Log Analytics workspace.

Example workspace customer ID used during the learning setup:

```text
7fe92b65-25f0-4e9f-bac4-a282d77635f3
```

Example query:

```bash
az monitor log-analytics query \
  --workspace "7fe92b65-25f0-4e9f-bac4-a282d77635f3" \
  --analytics-query "ContainerAppConsoleLogs_CL | where TimeGenerated > ago(24h) | where Log_s contains 'flask' or Log_s contains 'migration' or ContainerName_s contains 'employee' | order by TimeGenerated desc | take 100" \
  -o table
```

Workspace identifiers are environment-specific. Use the customer ID of your own workspace.

## Useful Azure CLI Inspection Commands

```bash
# Container Apps
az containerapp list -g rg-emp-test -o table
az containerapp show -n azure-emp-container-app -g rg-emp-test -o yaml

# Container Apps Jobs
az containerapp job list -g rg-emp-test -o table
az containerapp job show -n employee-db-migration-dev -g rg-emp-test -o yaml

# Container Apps Environment
az containerapp env list -g rg-emp-test -o table
az containerapp env show -n managedEnvironment-rgemptest-9add -g rg-emp-test -o yaml

# ACR
az acr repository list --name acremployeedevopstest2 -o table
az acr repository show-tags --name acremployeedevopstest2 --repository employee-management-api -o table
```

## Limitations

Authentication, authorization, rate limiting, and employee search/filtering are outside the scope of this project.

This is a learning implementation, not a complete production security architecture. Before production use, review network isolation, identity and access management, secret rotation, monitoring, availability, backups, database permissions, security testing, and operational requirements.

## Learning Outcomes

By completing this project, you can practice:
- Containerizing a Python application
- Running multi-container workloads with Docker Compose
- Writing and executing CI tests
- Building an Azure DevOps CI/CD pipeline
- Configuring a self-hosted agent
- Building and pushing Docker images to ACR
- Deploying to Azure Container Apps
- Managing PostgreSQL schema changes with migrations
- Running migrations through an Azure Container Apps Job
- Using Key Vault and managed identities
- Understanding branch policies and environment approvals
- Structuring a multi-stage deployment pipeline

---

**Built as a hands-on DevOps learning project.**
