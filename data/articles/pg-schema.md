# Why does PostgreSQL say relation does not exist when the table is present?

## Symptoms

An application receives SQLSTATE 42P01 after deployment even though an administrator can see the table. Separate sessions may connect to different databases or resolve schema names differently.

## Diagnosis

In psql, run the following read-only checks.

```sql
SELECT current_database(), current_user, current_schema();
SHOW search_path;
SELECT to_regclass('documents'), to_regclass('public.documents');
```

Use the application's database and role. If the qualified name resolves and the short name does not, compare schema visibility and search path. If both are absent, confirm the migration targeted the intended database and inspect case-sensitive object names.

## Resolution

Use the intended schema-qualified reference or correct the deployment's schema settings. Apply missing migrations through the project's migration process. Verify the original read succeeds using the application role.

## Escalation

Escalate if the schema history and deployed code disagree. Include the migration version, database, effective schema and failing relation name.
