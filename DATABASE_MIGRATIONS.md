# Database migrations

This API uses Flask-Migrate, which integrates Alembic with the existing Flask application factory and SQLAlchemy metadata. Schema changes are reviewed and applied as explicit, versioned scripts instead of being made when the API starts.

## Commands

- `flask --app wsgi:app db init` creates the Alembic configuration and `migrations/` directory once per repository. It does not inspect or change a database.
- `flask --app wsgi:app db migrate -m "describe schema change"` compares the registered SQLAlchemy models with the current database schema and writes a candidate migration. Review and edit the generated script before applying it; Alembic autogeneration may not detect every change.
- `flask --app wsgi:app db upgrade` applies pending migration scripts to the database configured by `DATABASE_URL`.

To generate a migration locally, configure `APP_ENV=development` and point `DATABASE_URL` at a local development PostgreSQL database, then run `flask --app wsgi:app db migrate -m "initial schema"`. Review the script against the intended schema and the existing database before applying it locally with `flask --app wsgi:app db upgrade`. Do not use autogeneration against a production database to establish the initial migration baseline.

Commit migration scripts to Git alongside the model changes. They are the shared, ordered record of schema changes needed by each environment; without them, another developer or deployment cannot reliably reproduce the database schema.

Migrations run separately from application startup so replica startup does not race to alter shared tables, and application boot remains independent of schema administration. A future Azure DevOps release stage can run `flask --app wsgi:app db upgrade` once as a gated deployment step, using the target environment's secret-managed `DATABASE_URL` and the same image or release package before routing traffic to the new application version. The current pipeline does not execute migrations.
