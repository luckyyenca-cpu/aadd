# architecture-contracts

## Activation
api,schema,contract. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Define owners, schemas, compatibility and versioning; validate consumers before changing contracts.

## Evidence / exit criteria
Contract diff and consumer compatibility tests.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Specify request/response, errors, versioning, schema nullability and compatibility; identify all consumers before changes.
- Run producer/consumer contract tests and migration compatibility tests; record breaking changes for approval.
