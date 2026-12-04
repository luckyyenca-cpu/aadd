# security-secrets

## Activation
secret,credential,token,key. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Scan tracked history and working tree with approved redacted scanner; inspect ignored configuration locally; revoke exposed credentials through owner.

## Evidence / exit criteria
Redacted finding IDs and rotation confirmation; never print values.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Scan tracked history and working tree with redaction; inspect ignored config locally without printing values; distinguish placeholders from credentials.
- If confirmed, revoke/rotate first; record only location and fingerprint, then rescan. Never rewrite history without approval.
