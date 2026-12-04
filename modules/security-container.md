# security-container

## Activation
docker,container,image. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Check pinned base image, non-root user, minimal capabilities, build secrets and image vulnerabilities.

## Evidence / exit criteria
Image digest, scan report and runtime privilege check.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Review base image pinning, non-root user, capabilities, mounts, secrets and build context; avoid privileged mode.
- Scan image/config; verify runtime user and read-only mounts where applicable; record image digest.
