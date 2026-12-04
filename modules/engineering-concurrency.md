# engineering-concurrency

## Activation
concurrency,race,offline,sync. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Identify shared state and ordering; use atomic operations, idempotency and bounded retries.

## Evidence / exit criteria
Concurrent/replay tests and invariant checks.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Identify shared state, transaction boundaries and retry semantics; use atomic operations and idempotency keys where appropriate.
- Test duplicate delivery, concurrent writes and interrupted operation; verify invariants and bounded retries.
