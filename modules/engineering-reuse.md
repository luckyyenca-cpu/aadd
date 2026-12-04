# engineering-reuse

## Activation
feature,code,refactor. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Search symbols and existing components first; reuse stable abstractions; avoid speculative generalization.

## Evidence / exit criteria
List reused symbols and rationale for new code.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Search symbols, callers, shared utilities and tests before adding code; compare semantics and error behavior.
- Record reused symbol or reason new abstraction is necessary; test existing callers.
