# security-infra

## Activation
infra,deploy,tls,cloud,config. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Inspect least privilege, network exposure, TLS, CORS, backup and CI permissions; separate environments.

## Evidence / exit criteria
Configuration scan and restore rehearsal evidence.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Review exposed ports, TLS, CORS, IAM, network boundaries, CI permissions and environment separation; deny default public access.
- Validate configuration offline first; test unauthorized access in approved staging; document exceptions and owner.
