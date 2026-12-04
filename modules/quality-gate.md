# quality-gate

## Activation
release,review,verify. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Run approved checks against current fingerprint; treat missing checks as blocked; require human approval separately.

## Evidence / exit criteria
Machine verification output plus independent review where required.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Derive required checks from reviewed risk; execute approved commands and inspect reports; distinguish automated result from human approval.
- Block missing, stale, malformed or failed evidence; never treat legacy declared PASS as release authorization.
