# engineering-errors

## Activation
error,exception,code. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Use typed or structured errors; preserve cause; avoid leaking internals; distinguish retryable failures.

## Evidence / exit criteria
Failure-path tests and sanitized logs.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Define expected failures and boundary handling; preserve causes, avoid swallowing errors, redact user-facing details.
- Test timeout, malformed input and dependency failure; verify cleanup and stable error contract.
