# devops-ci

## Activation
ci,release,deploy. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Use protected workflow and policy from trusted revision; pin actions; least privileges; no secrets in untrusted PR jobs.

## Evidence / exit criteria
CI run reference and required-check configuration verified by owner.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Separate trusted policy from untrusted changes; minimize job permissions; pin actions and protect secrets.
- Require checks on protected branches; verify failed check blocks merge in a test repository.
