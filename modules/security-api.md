# security-api

## Activation
api,endpoint,webhook. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Inventory endpoints and trust boundaries; validate schemas, authorization, quotas, replay protection and response fields.

## Evidence / exit criteria
Contract and unauthorized request tests; verify webhook signatures with synthetic data.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Inventory routes, methods, schemas and callers; reject unknown fields, oversized bodies and invalid types; enforce ownership, quotas and webhook replay controls.
- Test malformed payload, cross-tenant access, duplicate request and invalid signature; compare response fields against contract.
