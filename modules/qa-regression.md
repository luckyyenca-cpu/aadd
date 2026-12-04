# qa-regression

## Activation
release,refactor,fix. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Identify impacted consumers and invariants; run relevant regression and smoke tests; do not weaken assertions.

## Evidence / exit criteria
Regression matrix and actual results.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Identify affected callers, contracts and data paths; run focused tests then relevant wider suite.
- Compare baseline failures separately; rerun after final code change and record fingerprint.
