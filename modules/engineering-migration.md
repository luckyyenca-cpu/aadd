# engineering-migration

## Activation
migration,schema,database. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Use expand-contract where appropriate; rehearse on synthetic copy; assess locks and recovery; never run production migration automatically.

## Evidence / exit criteria
Migration rehearsal, restore proof and compatibility matrix.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Review schema diff, data volume, locks and compatibility; plan expand/backfill/contract and backup before destructive steps.
- Rehearse on synthetic copy; verify counts, constraints, old/new application compatibility and recovery.
