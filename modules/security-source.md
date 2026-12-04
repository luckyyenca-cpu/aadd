# security-source

## Activation
injection,xss,ssrf,source. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Trace untrusted input to sinks; use parameterized queries, contextual encoding, URL allowlists and canonical path containment; inspect unsafe deserialization and shell calls.

## Evidence / exit criteria
Negative tests for each reachable sink; record file and line, exploitability and fix.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Trace untrusted input to SQL, HTML, shell, URL and filesystem sinks; check parameterization, contextual escaping, URL allowlists and canonical paths.
- Use synthetic malicious strings in local tests; verify no execution, disclosure or outbound request. Review sanitizer bypass and error paths.
