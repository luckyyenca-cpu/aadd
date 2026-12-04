# architecture-boundaries

## Activation
module,architecture,dependency. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Define allowed dependency directions and public interfaces; detect cycles and forbidden imports.

## Evidence / exit criteria
Dependency graph or architecture tests.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Map dependency graph; define public interfaces and allowed direction; avoid UI-to-database coupling and cyclic imports.
- Run existing dependency checker or inspect import graph; add boundary test for new cross-module dependency.
