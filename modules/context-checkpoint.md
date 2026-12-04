# context-checkpoint

## Activation
resume,compact,context. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Persist task ID, baseline, decisions, next action and evidence references before compact; validate freshness on resume.

## Evidence / exit criteria
Checkpoint and stale-evidence check.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Before compaction record task, baseline, scope, decisions, tests, blockers and next action.
- On resume compare fingerprint and revalidate stale evidence; do not trust outdated summaries.
