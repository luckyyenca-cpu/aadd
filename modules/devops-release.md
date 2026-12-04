# devops-release

## Activation
release,deploy,rollback. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Check artifact identity, approvals, migration compatibility and rollback; separate verification from deployment.

## Evidence / exit criteria
Release checklist and rollback rehearsal; human authorization.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Identify artifact digest, migration, backup, rollout and rollback; obtain separate human approval.
- Verify staging smoke tests and recovery procedure; record exact release candidate and approval.
