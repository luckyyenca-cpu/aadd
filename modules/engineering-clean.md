# engineering-clean

## Activation
code,feature,refactor. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Use cohesive functions, explicit invariants, consistent naming and small diffs; avoid unrelated formatting.

## Evidence / exit criteria
Review diff and targeted tests.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Keep functions cohesive; use explicit names and types; avoid speculative abstraction and duplicated business rules.
- Run formatter/linter and focused tests; inspect diff for unrelated changes.
