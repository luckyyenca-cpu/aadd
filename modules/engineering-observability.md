# engineering-observability

## Activation
logging,metrics,tracing,incident. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Define useful events and correlation IDs; redact sensitive values; bound cardinality.

## Evidence / exit criteria
Synthetic failure trace and alert verification.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Define structured events, correlation IDs, metrics and alert thresholds; redact secrets and personal data.
- Simulate failure and verify traceability, actionable alert and absence of sensitive fields.
