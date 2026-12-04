# knowledge-adr

## Activation
decision,architecture,docs. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Record context, alternatives, decision, tradeoffs and supersession; keep documentation close to code.

## Evidence / exit criteria
ADR and affected contract references.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Record context, alternatives, decision, consequences and owner; link to relevant contracts.
- Check ADR against implementation; supersede rather than silently overwrite historical decisions.
