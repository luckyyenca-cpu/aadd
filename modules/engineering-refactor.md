# engineering-refactor

## Activation
refactor,cleanup. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Capture existing behavior, add characterization tests, change incrementally and preserve public interfaces.

## Evidence / exit criteria
Before/after regression results.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Capture behavior with characterization tests; make small reversible steps; preserve public interfaces unless approved.
- Compare before/after outputs, run regression and inspect diff for semantic changes.
