# security-data

## Activation
database,privacy,secret data. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Classify data, minimize collection, enforce tenant isolation, retention, encryption and least privilege; redact logs.

## Evidence / exit criteria
Data flow map and access/retention tests; no real sensitive data in evidence.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Map data lifecycle and classification; minimize collection, restrict access, redact logs, review retention, encryption and backup access.
- Use synthetic records; test export permissions, deletion policy and restoration in isolated environment.
