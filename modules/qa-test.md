# qa-test

## Activation
test,feature,code,fix. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Map acceptance criteria to unit/integration/E2E tests; include boundaries and failure cases; run targeted tests first.

## Evidence / exit criteria
Executed commands, exit codes, coverage of criteria; no fabricated PASS.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Map acceptance criteria to unit/integration/E2E tests; include boundary, negative and failure cases; isolate fixtures.
- Record exact commands, exit codes and uncovered criteria; never weaken assertions to pass.
