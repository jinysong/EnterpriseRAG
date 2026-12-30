# Database object missing after release

## Triage

**Trigger** · SQLSTATE 42P01 undefined_table

Check current_database and current_schema using the application role. Compare qualified and unqualified to_regclass results against deployment history.

1. If qualified lookup succeeds alone, consider how a previous responder corrected the schema-qualified query.
2. If both lookups fail and a migration is pending, review how the team applied the reviewed migration to the intended database.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Run the original read through the application and confirm schema compatibility on all instances.

**Escalation** · Send the database operations the timestamps, observed signal, branch tested and result. See `pg-schema.md` for the diagnostic procedure.
