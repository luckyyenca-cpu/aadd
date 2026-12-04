# security-remediation

## Activation
vulnerability,security,fix. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Deduplicate findings, verify reachability, prioritize impact, fix root cause and avoid blanket suppression.

## Evidence / exit criteria
Before/after negative test and scanner rerun; high/critical unresolved blocks release.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Deduplicate by root cause; verify findings before assigning severity; fix smallest safe boundary and assess related call sites.
- Rerun original reproducer, negative test and scanner; document unresolved findings and expiry of approved exceptions.
