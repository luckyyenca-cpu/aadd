# engineering-integrity

## Activation
database,transaction,data. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Define constraints and transaction boundaries; validate server-side; avoid partial writes.

## Evidence / exit criteria
Rollback, duplicate and constraint tests.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Define invariants and enforce at appropriate database/service boundaries; use constraints and transactions.
- Test invalid values, partial failure, duplicates and rollback; compare persisted state.
