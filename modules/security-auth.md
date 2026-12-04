# security-auth

## Activation
auth,login,session,rbac,permission. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Map identity lifecycle and roles; enforce server-side deny-by-default and object ownership; rotate sessions; check CSRF and rate limits.

## Evidence / exit criteria
Role/object access matrix including cross-tenant denial and expired session tests.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Inventory roles and object ownership; enforce authorization server-side on every operation; check session rotation, expiry, cookie flags and CSRF.
- Test anonymous, wrong role, wrong tenant, expired session and revoked access; verify no state change.
