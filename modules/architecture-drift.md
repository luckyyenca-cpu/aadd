# architecture-drift

## Activation
architecture,refactor,debt. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Compare implementation to ADRs; document deviations and incremental remediation, not wholesale rewrites.

## Evidence / exit criteria
ADR update and scoped debt register.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Compare current dependency graph and layout with ADRs; distinguish intentional changes from drift; prioritize debt by impact.
- Record concrete violations, owner, remediation and regression check; do not refactor unrelated code.
